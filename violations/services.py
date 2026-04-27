from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from datetime import timedelta
from .models import (
    ViolationType, Violation, ViolationReview,
    Accident, AccidentReview, Responsibility
)
from core.models import User
from vehicles.models import Vehicle


class ViolationService:
    """违章管理服务 - 实现自动查重和审核流程"""

    @staticmethod
    def create_violation(vehicle, violation_date, violation_location, violation_description,
                         driver=None, submitter=None, violation_type=None,
                         fine_amount=0, points=0, evidence_image=None, ticket_image=None):
        """创建违章记录"""
        violation = Violation.objects.create(
            vehicle=vehicle,
            violation_type=violation_type,
            violation_date=violation_date,
            violation_location=violation_location,
            violation_description=violation_description,
            driver=driver,
            submitter=submitter,
            fine_amount=fine_amount,
            points=points,
            evidence_image=evidence_image,
            ticket_image=ticket_image,
            status=Violation.Status.DRAFT
        )
        
        ViolationService.check_duplicate(violation)
        
        return violation

    @staticmethod
    def check_duplicate(violation):
        """检查违章记录是否重复
        
        查重规则：
        1. 同一车辆
        2. 同一违章时间（±5分钟）
        3. 同一违章地点
        4. 同一违章描述（相似内容）
        """
        time_range_start = violation.violation_date - timedelta(minutes=5)
        time_range_end = violation.violation_date + timedelta(minutes=5)
        
        duplicates = Violation.objects.filter(
            vehicle=violation.vehicle,
            violation_date__gte=time_range_start,
            violation_date__lte=time_range_end,
            violation_location__iexact=violation.violation_location
        ).exclude(id=violation.id)
        
        for dup in duplicates:
            if ViolationService._is_similar_description(violation.violation_description, dup.violation_description):
                violation.is_duplicate = True
                violation.duplicate_of = dup
                violation.save()
                return True, dup
        
        return False, None

    @staticmethod
    def _is_similar_description(desc1, desc2, threshold=0.6):
        """判断两个违章描述是否相似（简单相似度算法）"""
        if not desc1 or not desc2:
            return False
        
        desc1_lower = desc1.lower()
        desc2_lower = desc2.lower()
        
        if desc1_lower == desc2_lower:
            return True
        
        words1 = set(desc1_lower.split())
        words2 = set(desc2_lower.split())
        
        if not words1 or not words2:
            return False
        
        common = words1.intersection(words2)
        similarity = len(common) / max(len(words1), len(words2))
        
        return similarity >= threshold

    @staticmethod
    def submit_violation(violation, submitter=None):
        """提交违章记录供审核"""
        if violation.status != Violation.Status.DRAFT:
            raise ValueError(_('只能提交草稿状态的违章记录'))
        
        is_dup, dup_record = ViolationService.check_duplicate(violation)
        
        if is_dup:
            violation.is_duplicate = True
            violation.duplicate_of = dup_record
        
        violation.status = Violation.Status.PENDING
        violation.submitter = submitter
        violation.save()
        
        return violation

    @staticmethod
    @transaction.atomic
    def approve_violation(violation, reviewer, remarks=''):
        """审核通过违章记录"""
        if violation.status != Violation.Status.PENDING:
            raise ValueError(_('只能审核待审核状态的违章记录'))
        
        old_status = violation.status
        violation.status = Violation.Status.APPROVED
        violation.reviewed_by = reviewer
        violation.review_remarks = remarks
        violation.reviewed_at = timezone.now()
        violation.save()
        
        ViolationReview.objects.create(
            violation=violation,
            reviewer=reviewer,
            from_status=old_status,
            to_status=Violation.Status.APPROVED,
            remarks=remarks or _('违章记录审核通过')
        )
        
        return violation

    @staticmethod
    @transaction.atomic
    def reject_violation(violation, reviewer, remarks=''):
        """审核驳回违章记录"""
        if violation.status != Violation.Status.PENDING:
            raise ValueError(_('只能审核待审核状态的违章记录'))
        
        old_status = violation.status
        violation.status = Violation.Status.REJECTED
        violation.reviewed_by = reviewer
        violation.review_remarks = remarks
        violation.reviewed_at = timezone.now()
        violation.save()
        
        ViolationReview.objects.create(
            violation=violation,
            reviewer=reviewer,
            from_status=old_status,
            to_status=Violation.Status.REJECTED,
            remarks=remarks or _('违章记录审核驳回')
        )
        
        return violation

    @staticmethod
    @transaction.atomic
    def mark_violation_paid(violation, paid_by, remarks=''):
        """标记违章已处理"""
        if violation.status != Violation.Status.APPROVED:
            raise ValueError(_('只能将已通过的违章标记为已处理'))
        
        old_status = violation.status
        violation.status = Violation.Status.PAID
        violation.paid_by = paid_by
        violation.paid_at = timezone.now()
        violation.save()
        
        ViolationReview.objects.create(
            violation=violation,
            reviewer=paid_by,
            from_status=old_status,
            to_status=Violation.Status.PAID,
            remarks=remarks or _('违章已处理完成')
        )
        
        return violation

    @staticmethod
    def find_duplicates(vehicle, violation_date, violation_location, violation_description, exclude_id=None):
        """查找重复违章记录"""
        time_range_start = violation_date - timedelta(minutes=5)
        time_range_end = violation_date + timedelta(minutes=5)
        
        query = Violation.objects.filter(
            vehicle=vehicle,
            violation_date__gte=time_range_start,
            violation_date__lte=time_range_end,
            violation_location__iexact=violation_location
        )
        
        if exclude_id:
            query = query.exclude(id=exclude_id)
        
        duplicates = []
        for violation in query:
            if ViolationService._is_similar_description(violation_description, violation.violation_description):
                duplicates.append(violation)
        
        return duplicates

    @staticmethod
    def get_pending_violations():
        """获取待审核的违章记录"""
        return Violation.objects.filter(
            status=Violation.Status.PENDING
        ).order_by('-violation_date')

    @staticmethod
    def get_duplicate_violations():
        """获取标记为重复的违章记录"""
        return Violation.objects.filter(
            is_duplicate=True
        ).order_by('-violation_date')


class AccidentService:
    """事故管理服务 - 实现审核流程"""

    @staticmethod
    def create_accident(vehicle, accident_date, accident_location, accident_description,
                        severity=Accident.Severity.MINOR, driver=None, submitter=None,
                        other_party_info='', witness_info='', vehicle_damage='',
                        personal_injury='', property_damage='', estimated_loss=0,
                        police_report_no='', insurance_claim_no=''):
        """创建事故记录"""
        accident = Accident.objects.create(
            vehicle=vehicle,
            accident_date=accident_date,
            accident_location=accident_location,
            accident_description=accident_description,
            severity=severity,
            driver=driver,
            submitter=submitter,
            other_party_info=other_party_info,
            witness_info=witness_info,
            vehicle_damage=vehicle_damage,
            personal_injury=personal_injury,
            property_damage=property_damage,
            estimated_loss=estimated_loss,
            police_report_no=police_report_no,
            insurance_claim_no=insurance_claim_no,
            status=Accident.Status.DRAFT
        )
        return accident

    @staticmethod
    def submit_accident(accident, submitter=None):
        """提交事故记录供审核"""
        if accident.status != Accident.Status.DRAFT:
            raise ValueError(_('只能提交草稿状态的事故记录'))
        
        accident.status = Accident.Status.PENDING
        if submitter:
            accident.submitter = submitter
        accident.save()
        
        return accident

    @staticmethod
    @transaction.atomic
    def approve_accident(accident, reviewer, remarks=''):
        """审核通过事故记录"""
        if accident.status != Accident.Status.PENDING:
            raise ValueError(_('只能审核待审核状态的事故记录'))
        
        old_status = accident.status
        accident.status = Accident.Status.APPROVED
        accident.reviewed_by = reviewer
        accident.review_remarks = remarks
        accident.reviewed_at = timezone.now()
        accident.save()
        
        AccidentReview.objects.create(
            accident=accident,
            reviewer=reviewer,
            from_status=old_status,
            to_status=Accident.Status.APPROVED,
            remarks=remarks or _('事故记录审核通过')
        )
        
        return accident

    @staticmethod
    @transaction.atomic
    def reject_accident(accident, reviewer, remarks=''):
        """审核驳回事故记录"""
        if accident.status != Accident.Status.PENDING:
            raise ValueError(_('只能审核待审核状态的事故记录'))
        
        old_status = accident.status
        accident.status = Accident.Status.REJECTED
        accident.reviewed_by = reviewer
        accident.review_remarks = remarks
        accident.reviewed_at = timezone.now()
        accident.save()
        
        AccidentReview.objects.create(
            accident=accident,
            reviewer=reviewer,
            from_status=old_status,
            to_status=Accident.Status.REJECTED,
            remarks=remarks or _('事故记录审核驳回')
        )
        
        return accident

    @staticmethod
    @transaction.atomic
    def mark_accident_resolved(accident, resolved_by, actual_loss=0, insurance_claim=0, remarks=''):
        """标记事故已处理"""
        if accident.status != Accident.Status.APPROVED:
            raise ValueError(_('只能将已通过的事故标记为已处理'))
        
        old_status = accident.status
        accident.status = Accident.Status.RESOLVED
        accident.actual_loss = actual_loss
        accident.insurance_claim = insurance_claim
        accident.resolved_at = timezone.now()
        accident.save()
        
        AccidentReview.objects.create(
            accident=accident,
            reviewer=resolved_by,
            from_status=old_status,
            to_status=Accident.Status.RESOLVED,
            remarks=remarks or _('事故已处理完成')
        )
        
        return accident

    @staticmethod
    def add_responsibility(accident, party_type, party_name, responsibility_level,
                           responsibility_percentage=0, amount=0, remarks=''):
        """添加责任认定"""
        responsibility = Responsibility.objects.create(
            accident=accident,
            party_type=party_type,
            party_name=party_name,
            responsibility_level=responsibility_level,
            responsibility_percentage=responsibility_percentage,
            amount=amount,
            remarks=remarks
        )
        return responsibility

    @staticmethod
    def get_pending_accidents():
        """获取待审核的事故记录"""
        return Accident.objects.filter(
            status=Accident.Status.PENDING
        ).order_by('-accident_date')

    @staticmethod
    def get_unresolved_accidents():
        """获取未处理的事故记录"""
        return Accident.objects.filter(
            status__in=[Accident.Status.DRAFT, Accident.Status.PENDING, Accident.Status.APPROVED]
        ).order_by('-accident_date')
