from apps.accounts.models import Member

from .models import Activity

# 자료를 올릴 수 있는 등급. 휴회원은 제외한다.
CONTRIBUTOR_ROLES = (Member.Role.MEMBER, Member.Role.LEADER, Member.Role.ADMIN)

# 등급과 별개로 Admin에서 사람마다 주는 권한(Activity.Meta.permissions). 프로젝트에만 적용된다.
# 예: 졸업생 PM 계정에 MANAGE_PROJECTS를 주면 모든 팀의 프로젝트를 보고 자료를 올리고 고친다.
VIEW_PROJECTS = "activities.view_all_projects"
MANAGE_PROJECTS = "activities.manage_project_materials"


def is_admin(user):
    return user.is_authenticated and user.role == Member.Role.ADMIN


def can_view_all_projects(user):
    """숨긴 프로젝트와 모든 프로젝트의 비공개 자료를 볼 수 있는지. 올리기 권한이 있으면 보기도 된다."""
    return user.is_authenticated and (user.has_perm(VIEW_PROJECTS) or user.has_perm(MANAGE_PROJECTS))


def _is_participant(user, activity):
    # filter() 대신 all()을 훑어, 상세 응답처럼 참여자를 미리 불러온 경우 쿼리를 다시 하지 않는다.
    return any(entry.member_id == user.pk for entry in activity.members.all())


def _manages_project(user, activity):
    return activity.kind == Activity.Kind.PROJECT and user.has_perm(MANAGE_PROJECTS)


def can_contribute(user, activity):
    """자료를 올릴 수 있는지. 운영진은 모든 활동, 정회원 이상은 본인이 참여한 활동에만 올린다.

    프로젝트 관리 권한이 있으면 등급과 상관없이 모든 프로젝트에 올린다.
    보관된 활동은 기록을 지키기 위해 운영진만 손댈 수 있다.
    """
    if not user.is_authenticated:
        return False
    if is_admin(user):
        return True
    if activity.status == activity.Status.ARCHIVED:
        return False
    if _manages_project(user, activity):
        return True
    return user.role in CONTRIBUTOR_ROLES and _is_participant(user, activity)


def can_edit_material(user, material):
    """자료 수정·삭제. 운영진, 프로젝트 관리 권한이 있는 사람, 또는 지금도 올릴 자격이 있는 본인."""
    if is_admin(user):
        return True
    if not can_contribute(user, material.activity):
        return False
    return material.author_id == user.pk or _manages_project(user, material.activity)


def can_view_private(user, activity):
    """비공개 자료를 볼 수 있는지. 운영진, 그 활동의 참여자(계정을 연결한 사람), 프로젝트 열람 권한이 있는 사람."""
    if not user.is_authenticated:
        return False
    if is_admin(user):
        return True
    if activity.kind == Activity.Kind.PROJECT and can_view_all_projects(user):
        return True
    return _is_participant(user, activity)


def can_view_material(user, material):
    return material.is_public or can_view_private(user, material.activity)
