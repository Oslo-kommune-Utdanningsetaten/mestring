from .. import models, serializers
from django.db.models import Q, Prefetch, Exists, OuterRef, Count
from datetime import datetime
from rest_framework import viewsets
from rest_framework.filters import OrderingFilter
from rest_framework.exceptions import ValidationError
from drf_spectacular.utils import extend_schema, OpenApiParameter, extend_schema_view
from rest_access_policy import AccessViewSetMixin
from mastery.access_policies import GroupAccessPolicy, SchoolAccessPolicy, SubjectAccessPolicy, UserAccessPolicy, GoalAccessPolicy, RoleAccessPolicy, MasterySchemaAccessPolicy, ObservationAccessPolicy, UserSchoolAccessPolicy, UserGroupAccessPolicy, DataMaintenanceTaskAccessPolicy, StatusAccessPolicy, StatusCategoryAccessPolicy, TagCollectionAccessPolicy, TitleCollectionAccessPolicy
from .api_functions import get_request_param
from .school_year_functions import calculate_school_year_utc_range
from ..constants import GROUP_TYPE_BASIS, GROUP_TYPE_TEACHING, ROLE_NAME_STUDENT
import logging

logger = logging.getLogger(__name__)

# Define common query parameters for filtering by creation date
CREATED_RANGE_PARAMETERS = [
    OpenApiParameter(
        name='created_before',
        description='Filter by created_at timestamp. Only return rows created before this timestamp (ISO 8601 format) e.g. 2025-10-30 or 2025-10-30T14:30:00',
        required=False,
        type={'type': 'string'},
        location=OpenApiParameter.QUERY
    ),
    OpenApiParameter(
        name='created_after',
        description='Filter by created_at timestamp. Only return rows created after this timestamp (ISO 8601 format) e.g. 2025-10-30 or 2025-10-30T14:30:00',
        required=False,
        type={'type': 'string'},
        location=OpenApiParameter.QUERY
    ),
]

# Define common query parameter for filtering by soft-deleted status
DELETED_FILTER_PARAMETER = OpenApiParameter(
    name='deleted',
    description='Filter by soft-deleted status: "exclude" (default, only non-deleted), "include" (both deleted and non-deleted), or "only" (only deleted)',
    required=False, type={'type': 'string', 'enum': ['exclude', 'include', 'only']},
    location=OpenApiParameter.QUERY)


def apply_deleted_filter(query_params, qs):
    deleted_param, _ = get_request_param(query_params, 'deleted')
    if deleted_param == 'only':
        # Only deleted items
        return qs.filter(deleted_at__isnull=False)
    elif deleted_param == 'include':
        # All items, deleted and non-deleted
        return qs
    # Default: non-deleted
    return qs.filter(deleted_at__isnull=True)


def apply_created_filter(query_params, qs):
    created_after_param, created_after_set = get_request_param(query_params, 'created_after')
    created_before_param, created_before_set = get_request_param(query_params, 'created_before')

    if created_after_set:
        try:
            created_after_dt = datetime.fromisoformat(created_after_param)
            qs = qs.filter(created_at__gt=created_after_dt)
        except ValueError:
            raise ValidationError(
                {'error': 'invalid-parameter',
                 'message': 'The "created_after" parameter must be a valid ISO 8601 datetime string.'})

    if created_before_set:
        try:
            created_before_dt = datetime.fromisoformat(created_before_param)
            qs = qs.filter(created_at__lt=created_before_dt)
        except ValueError:
            raise ValidationError(
                {'error': 'invalid-parameter',
                 'message': 'The "created_before" parameter must be a valid ISO 8601 datetime string.'})

    return qs


def apply_valid_group_filter(query_params, qs):
    valid_param, valid_set = get_request_param(query_params, 'valid')

    if valid_set and valid_param == 'include':
        # All groups, valid and non-valid
        return qs
    elif valid_set and valid_param == 'exclude':
        # Only invalid groups
        return qs.outside_validity_period()
    else:
        # Default, include only valid groups
        return qs.within_validity_period()


def apply_limit_filter(query_params, qs):
    limit_param, _ = get_request_param(query_params, 'limit')

    if limit_param and limit_param.isdigit():
        # Apply limit filter
        return qs[:int(limit_param)]
    else:
        # By default, no limit
        return qs


class FingerprintViewSetMixin:

    def perform_create(self, serializer):
        super().perform_create(serializer)
        instance = getattr(serializer, "instance", None)
        instance.created_by = self.request.user
        instance.updated_by = self.request.user
        instance.save(update_fields=["created_by", "updated_by"])

    def perform_update(self, serializer):
        super().perform_update(serializer)
        instance = getattr(serializer, "instance", None)
        instance.updated_by = self.request.user
        instance.save(update_fields=["updated_by"])


@extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter(
                name='is_service_enabled',
                description='Filter schools by whether the mastery service is enabled',
                required=False,
                type={'type': 'boolean'},
                location=OpenApiParameter.QUERY
            )
        ]
    )
)
class SchoolViewSet(FingerprintViewSetMixin, AccessViewSetMixin, viewsets.ModelViewSet):
    queryset = models.School.objects.all()
    serializer_class = serializers.SchoolSerializer
    filterset_fields = ['is_service_enabled']
    access_policy = SchoolAccessPolicy

    def get_queryset(self):
        qs = self.access_policy().scope_queryset(self.request, super().get_queryset())
        qs = apply_created_filter(self.request.query_params, qs)
        return qs


@extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter(
                name='school',
                description='Filter users by School ID (users in any group of that school)',
                required=True,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='ids',
                description='Only return users with these IDs (comma-separated list of user ids)',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='roles',
                description='Filter users by roles the users have. Comma-separated list of role names (student, teacher, staff, admin, inspector)',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='teacher',
                description='Filter users by what kind of groups the teach. Implies roles=teacher. Value should be either "basis" or "teaching".',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='groups',
                description='Filter users by group membership. Comma-separated list of group IDs',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            DELETED_FILTER_PARAMETER,
            *CREATED_RANGE_PARAMETERS,
        ]
    )
)
class UserViewSet(FingerprintViewSetMixin, AccessViewSetMixin, viewsets.ModelViewSet):
    queryset = models.User.objects.all()
    serializer_class = serializers.UserSerializer
    access_policy = UserAccessPolicy

    def get_queryset(self):
        qs = self.access_policy().scope_queryset(self.request, super().get_queryset()).order_by('name')

        qs = apply_deleted_filter(self.request.query_params, qs)
        qs = apply_created_filter(self.request.query_params, qs)

        if self.action == 'list':
            school_param, _ = get_request_param(self.request.query_params, 'school')
            ids_param, _ = get_request_param(self.request.query_params, 'ids')
            roles_param, _ = get_request_param(self.request.query_params, 'roles')
            groups_param, _ = get_request_param(self.request.query_params, 'groups')
            teacher_param, _ = get_request_param(self.request.query_params, 'teacher')
            include_superadmins = False

            if not school_param:
                raise ValidationError(
                    {'error': 'missing-parameter', 'message': 'The "school" query parameter is required.'})

            # Build filters additively based on provided parameters
            # Start with base filters for both possible paths (user_groups and user_schools)
            user_group_filters = Q(
                user_groups__group__school_id=school_param,
                user_groups__deleted_at__isnull=True
            )
            user_school_filters = Q(user_schools__school_id=school_param)

            # Add group filter if specified (only applies to user_groups path)
            if groups_param:
                group_ids = [group.strip() for group in groups_param.split(',') if group]
                if group_ids:
                    user_group_filters &= Q(user_groups__group_id__in=group_ids)

            # Add role filter if specified (applies to both paths)
            if roles_param:
                role_names = [role.strip() for role in roles_param.split(',') if role]
                if role_names:
                    user_group_filters &= Q(user_groups__role__name__in=role_names)
                    user_school_filters &= Q(user_schools__role__name__in=role_names)
                    include_superadmins = 'superadmin' in role_names

            # Add filter for what kind of teacher the user is
            if teacher_param:
                user_group_filters &= Q(user_groups__group__type=teacher_param,
                                        user_groups__role__name__in=['teacher'])

            # Add user id filter if specified
            if ids_param:
                user_ids = [user_id.strip() for user_id in ids_param.split(',') if user_id]
                if user_ids:
                    qs = qs.filter(id__in=user_ids)

            # Apply filters: if groups specified, only via user_groups; otherwise both paths
            if groups_param:
                # Groups param restricts to only the user_groups path
                qs = qs.filter(user_group_filters)
            else:
                # No groups: users can match via either user_groups OR user_schools
                qs = qs.filter(user_group_filters | user_school_filters)

            # If filtering by roles and superadmin is included, also include superadmins who may not have a UserSchool or UserGroup entry
            if include_superadmins:
                qs = qs | self.access_policy().scope_queryset(self.request, super().get_queryset()).filter(is_superadmin=True)

        return qs.distinct()


@extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter(
                name='school',
                description='School ID',
                required=True,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='user',
                description='User ID',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='role',
                description='Role name (e.g., student, teacher, staff, admin, inspector)',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            DELETED_FILTER_PARAMETER,
            *CREATED_RANGE_PARAMETERS,
        ]
    )
)
class UserSchoolViewSet(FingerprintViewSetMixin, AccessViewSetMixin, viewsets.ModelViewSet):
    queryset = models.UserSchool.objects.all()
    serializer_class = serializers.NestedUserSchoolSerializer
    access_policy = UserSchoolAccessPolicy

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return serializers.UserSchoolSerializer
        return serializers.NestedUserSchoolSerializer

    def get_queryset(self):
        qs = self.access_policy().scope_queryset(self.request, super().get_queryset())
        qs = apply_deleted_filter(self.request.query_params, qs)
        qs = apply_created_filter(self.request.query_params, qs)

        if self.action == 'list':
            school_param, _ = get_request_param(self.request.query_params, 'school')
            user_param, _ = get_request_param(self.request.query_params, 'user')
            role_param, _ = get_request_param(self.request.query_params, 'role')

            if not school_param:
                raise ValidationError({'error': 'missing-parameter',
                                      'message': 'The "school" parameter is required.'})

            qs = qs.filter(school_id=school_param)
            if user_param:
                qs = qs.filter(user_id=user_param)
            if role_param:
                qs = qs.filter(role__name=role_param)

        # non-list actions (retrieve, create, update, destroy) do not require parameters
        return qs.distinct()


@extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter(
                name='school',
                description='School ID',
                required=True,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='group',
                description='Group ID',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='user',
                description='User ID',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='role',
                description='Role name (e.g., student, teacher, staff, admin, inspector)',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            DELETED_FILTER_PARAMETER,
            *CREATED_RANGE_PARAMETERS,
        ]
    )
)
class UserGroupViewSet(FingerprintViewSetMixin, AccessViewSetMixin, viewsets.ModelViewSet):
    queryset = models.UserGroup.objects.all()
    serializer_class = serializers.NestedUserGroupSerializer
    access_policy = UserGroupAccessPolicy

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return serializers.UserGroupSerializer
        return serializers.NestedUserGroupSerializer

    def get_queryset(self):
        qs = self.access_policy().scope_queryset(self.request, super().get_queryset())
        qs = apply_deleted_filter(self.request.query_params, qs)
        qs = apply_created_filter(self.request.query_params, qs)

        if self.action == 'list':
            school_param, _ = get_request_param(self.request.query_params, 'school')
            group_param, _ = get_request_param(self.request.query_params, 'group')
            user_param, _ = get_request_param(self.request.query_params, 'user')
            role_param, _ = get_request_param(self.request.query_params, 'role')

            if not school_param:
                raise ValidationError({'error': 'missing-parameter',
                                      'message': 'The "school" parameter is required.'})

            qs = qs.filter(group__school_id=school_param)
            if user_param:
                qs = qs.filter(user_id=user_param)
            if group_param:
                qs = qs.filter(group_id=group_param)
            if role_param:
                qs = qs.filter(role__name=role_param)

        # non-list actions (retrieve, create, update, destroy) do not require parameters
        return qs.distinct()


@extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter(
                name='ids',
                description='Filter by ids (comma-separated list of group ids, e.g., xyx,123)',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='school',
                description='Filter groups by School ID (groups at school)',
                required=True,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='type',
                description='Filter groups by type (e.g., teaching, basis)',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='user',
                description='Filter groups by user ID (groups where the user is a member)',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='roles',
                description='Filter groups by roles a user has in that group (comma-separated list of role names, e.g., student,teacher)',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='subject',
                description='Filter groups by the subject their subject',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='enabled',
                description='Filter groups by whether they are enabled for use: "only" (default, only enabled), "include" (both enabled and disabled), or "exclude" (only disabled)',
                required=False,
                type={'type': 'string', 'enum': ['exclude', 'include', 'only']},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='valid',
                description='Filter groups by wether they are valid by date: "only" (default, only valid), "include" (both valid and non-valid), or "exclude" (only non-valid)',
                required=False,
                type={'type': 'string', 'enum': ['exclude', 'include', 'only']},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='members_count_lte',
                description='Groups with members count less than or equal to this value',
                required=False,
                type={'type': 'number'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='members_count_gte',
                description='Groups with members count greater than or equal to this value',
                required=False,
                type={'type': 'number'},
                location=OpenApiParameter.QUERY
            ),
            DELETED_FILTER_PARAMETER,
            *CREATED_RANGE_PARAMETERS,
        ]
    )
)
class GroupViewSet(FingerprintViewSetMixin, AccessViewSetMixin, viewsets.ModelViewSet):
    queryset = models.Group.objects.all()
    serializer_class = serializers.GroupSerializer
    access_policy = GroupAccessPolicy

    def get_queryset(self):
        qs = self.access_policy().scope_queryset(self.request, super().get_queryset()).order_by('display_name')
        qs = apply_deleted_filter(self.request.query_params, qs)
        qs = apply_created_filter(self.request.query_params, qs)

        if self.action == 'list':
            # Filter listed groups by validity; retrieving a single group by ID does not filter by validity
            qs = apply_valid_group_filter(self.request.query_params, qs)
            school_param, _ = get_request_param(self.request.query_params, 'school')
            type_param, _ = get_request_param(self.request.query_params, 'type')
            user_param, _ = get_request_param(self.request.query_params, 'user')
            subject_param, _ = get_request_param(self.request.query_params, 'subject')
            roles_param, _ = get_request_param(self.request.query_params, 'roles')
            ids_param, _ = get_request_param(self.request.query_params, 'ids')
            enabled_param, _ = get_request_param(self.request.query_params, 'enabled')
            members_count_lte_param, _ = get_request_param(
                self.request.query_params, 'members_count_lte')
            members_count_gte_param, _ = get_request_param(
                self.request.query_params, 'members_count_gte')

            if not school_param:
                raise ValidationError(
                    {'error': 'missing-parameter', 'message': 'The "school" query parameter is required.'})

            if roles_param and not user_param:
                logger.warning(
                    'The "roles" parameter was provided without the "user" parameter. This is probably a unintended.')

            # Apply school filter
            qs = qs.filter(school_id=school_param)

            # Apply type filter if specified
            if type_param:
                qs = qs.filter(type=type_param.lower())

            # Build user_groups filters additively if user or roles are specified
            if user_param or roles_param:
                user_groups_filters = Q(user_groups__deleted_at__isnull=True)

                if user_param:
                    user_groups_filters &= Q(user_groups__user_id=user_param)

                if roles_param:
                    role_names = [role.strip() for role in roles_param.split(',') if role]
                    if role_names:
                        user_groups_filters &= Q(user_groups__role__name__in=role_names)

                qs = qs.filter(user_groups_filters)

            # Apply subject filter if specified
            if subject_param:
                qs = qs.filter(subject_id=subject_param)

            # Apply ids filter if specified
            if ids_param:
                ids = [id.strip() for id in ids_param.split(',') if id]
                if ids:
                    qs = qs.filter(id__in=ids)

            # Apply enabled filter
            if enabled_param:
                if enabled_param == 'exclude':
                    qs = qs.filter(is_enabled=False)  # Only disabled groups
                elif enabled_param == 'only':
                    qs = qs.filter(is_enabled=True)  # Only enabled groups
                elif enabled_param == 'include':
                    qs = qs  # All groups, deleted and non-deleted
                else:
                    logger.warning("Unknown value for 'enabled' parameter: %s", enabled_param)
            else:
                qs = qs.filter(is_enabled=True)  # default

            # Apply members count filters. Only accessible user_groups are counted
            if members_count_lte_param or members_count_gte_param:
                accessible_user_group_ids = UserGroupAccessPolicy().scope_queryset(
                    self.request,
                    models.UserGroup.objects.filter(deleted_at__isnull=True)
                ).values_list('id', flat=True)
                qs = qs.annotate(
                    members_count=Count(
                        'user_groups',
                        filter=Q(user_groups__id__in=accessible_user_group_ids),
                        distinct=True
                    )
                )

                if members_count_lte_param:
                    try:
                        members_count_lte = int(members_count_lte_param)
                    except ValueError:
                        raise ValidationError(
                            {'error': 'invalid-parameter',
                             'message': 'The "members_count_lte" parameter must be a valid integer.'})
                    qs = qs.filter(members_count__lte=members_count_lte)

                if members_count_gte_param:
                    try:
                        members_count_gte = int(members_count_gte_param)
                    except ValueError:
                        raise ValidationError(
                            {'error': 'invalid-parameter',
                             'message': 'The "members_count_gte" parameter must be a valid integer.'})
                    qs = qs.filter(members_count__gte=members_count_gte)

            return qs

        # non-list actions (retrieve, create, update, destroy) do not require parameters
        return qs.distinct()


@extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter(
                name='school',
                description='All subjects belonging to school, either directly via owned_by_school or via groups belonging to school',
                required=True,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='students',
                description='Filter subjects by student participation. Comma-separated list of user IDs',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='members_of_groups',
                description='Filter subjects by what the members of the given groups are enrolled in: subjects of any of their group memberships, or of their individual goals. Comma-separated list of group IDs',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='is_owned_by_school',
                description='Filter subjects on whether they are owned by the given school',
                required=False,
                type={'type': 'boolean'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='school_year',
                description='Filter subjects by groups valid for, or goals created in, the given school year. Use "all" for all school years',
                required=True,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            DELETED_FILTER_PARAMETER,
            *CREATED_RANGE_PARAMETERS,
        ]
    )
)
class SubjectViewSet(FingerprintViewSetMixin, AccessViewSetMixin, viewsets.ModelViewSet):
    queryset = models.Subject.objects.all()
    serializer_class = serializers.SubjectSerializer
    access_policy = SubjectAccessPolicy

    def get_queryset(self):
        qs = self.access_policy().scope_queryset(self.request, super().get_queryset()).order_by('display_name')
        qs = apply_deleted_filter(self.request.query_params, qs)
        qs = apply_created_filter(self.request.query_params, qs)

        if self.action == 'list':
            school_param, _ = get_request_param(self.request.query_params, 'school')
            student_ids_param, _ = get_request_param(self.request.query_params, 'students')
            school_year_param, _ = get_request_param(self.request.query_params, 'school_year')
            members_of_groups_param, _ = get_request_param(self.request.query_params, 'members_of_groups')

            is_owned_by_school_param, is_owned_set = get_request_param(
                self.request.query_params, 'is_owned_by_school')

            # Require school
            if not school_param:
                raise ValidationError(
                    {'error': 'missing-parameter', 'message': 'The "school" query parameter is required.'})

            # Require school_year
            if not school_year_param:
                raise ValidationError(
                    {'error': 'missing-parameter',
                     'message': 'The "school_year" query parameter is required.'})

            if school_year_param != 'all':
                valid_from, valid_to = calculate_school_year_utc_range(school_year_param)

            qs = qs.filter(
                Q(owned_by_school_id=school_param) |
                Exists(models.Group.objects.filter(subject_id=OuterRef('pk'), school_id=school_param)) |
                Exists(models.Goal.objects.filter(subject_id=OuterRef('pk'), school_id=school_param))
            )

            if members_of_groups_param:
                group_ids = [group_id.strip()
                             for group_id in members_of_groups_param.split(',') if group_id]
                if group_ids:
                    user_groups = models.UserGroup.objects.filter(
                        group_id__in=group_ids,
                        deleted_at__isnull=True,
                        group__is_enabled=True
                    )
                    if school_year_param != 'all':
                        user_groups = user_groups.filter(
                            group__school_id=school_param,
                            group__valid_from__lt=valid_to,
                            group__valid_to__gt=valid_from
                        )

                    # find all users in these groups, distinct by user id
                    student_ids = user_groups.values_list('user_id', flat=True).distinct()

                    # find subjects linked to any group membership of these users
                    member_groups = models.UserGroup.objects.filter(
                        user_id__in=student_ids,
                        deleted_at__isnull=True,
                        group__is_enabled=True,
                        group__subject_id__isnull=False
                    )
                    if school_year_param != 'all':
                        member_groups = member_groups.filter(
                            group__school_id=school_param,
                            group__valid_from__lt=valid_to,
                            group__valid_to__gt=valid_from
                        )
                    subject_ids_via_groups = member_groups.values_list(
                        'group__subject_id', flat=True).distinct()

                    # find subjects linked directly to individual goals
                    member_goals = models.Goal.objects.filter(student_id__in=student_ids)
                    if school_year_param != 'all':
                        member_goals = member_goals.filter(
                            school_id=school_param,
                            created_at__gte=valid_from,
                            created_at__lt=valid_to
                        )
                    subject_ids_via_goals = member_goals.values_list('subject_id', flat=True).distinct()

                    qs = qs.filter(
                        Q(pk__in=subject_ids_via_groups) |
                        Q(pk__in=subject_ids_via_goals)
                    )

            if student_ids_param:
                student_ids = [student_id.strip()
                               for student_id in student_ids_param.split(',') if student_id]
                if student_ids:
                    user_groups = models.UserGroup.objects.filter(
                        group__subject_id=OuterRef('pk'),
                        user_id__in=student_ids,
                        deleted_at__isnull=True,
                        group__is_enabled=True
                    )
                    if school_year_param != 'all':
                        user_groups = user_groups.filter(
                            group__school_id=school_param,
                            group__valid_from__lt=valid_to,
                            group__valid_to__gt=valid_from
                        )

                    student_goals = models.Goal.objects.filter(
                        subject_id=OuterRef('pk'),
                        student_id__in=student_ids
                    )
                    if school_year_param != 'all':
                        student_goals = student_goals.filter(
                            school_id=school_param,
                            created_at__gte=valid_from,
                            created_at__lt=valid_to
                        )

                    qs = qs.filter(
                        # when querying by student_ids, include only subjects where the groups are enabled
                        Exists(user_groups) |
                        Exists(student_goals)
                    )

            if school_year_param != 'all':
                # Filter subjects by groups valid for, or goals created in, the given school year
                qs = qs.filter(
                    Q(
                        groups__school_id=school_param,
                        groups__valid_from__lt=valid_to,
                        groups__valid_to__gt=valid_from
                    ) |
                    Q(
                        goals__school_id=school_param,
                        goals__created_at__gte=valid_from,
                        goals__created_at__lt=valid_to
                    )
                )

            if is_owned_set:
                if is_owned_by_school_param:
                    qs = qs.filter(owned_by_school_id=school_param)
                else:
                    qs = qs.filter(owned_by_school_id=None)
            return qs.distinct()
        # non-list actions (retrieve, create, update, destroy) do not require parameters
        return qs


@extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter(
                name='school',
                description='Filter goals by school',
                required=True,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='student',
                description='Filter goals by the student owning them. Using this parameter will return both individual goals and group goals where the student is a member.',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='subject',
                description='Filter goals by subject',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='group',
                description='Filter goals by group',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='individual',
                description='Filter goals by whether they are individual: "only" (only individual goals), "exclude" (only group goals), "include" (default, both individual and group goals)',
                required=False,
                type={'type': 'string', 'enum': ['only', 'exclude', 'include']},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='return_fields',
                description='Only return these fields from goal objects (comma-separated list of field names). Cannot be used together with include_observations.',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='include_observations',
                description='Include related observations in the response. Cannot be used together with return_fields.',
                required=False,
                type={'type': 'boolean'},
                location=OpenApiParameter.QUERY
            ),
            DELETED_FILTER_PARAMETER,
            *CREATED_RANGE_PARAMETERS,
        ]
    )
)
class GoalViewSet(FingerprintViewSetMixin, AccessViewSetMixin, viewsets.ModelViewSet):
    queryset = models.Goal.objects.all()
    serializer_class = serializers.GoalSerializer
    filter_backends = [OrderingFilter]
    ordering_fields = ['created_at', 'updated_at', 'title', 'sort_order']
    ordering = ['sort_order']
    access_policy = GoalAccessPolicy

    # Override get_serializer to support dynamic return fields for list action
    def get_serializer(self, *args, **kwargs):
        return_fields_param, _ = get_request_param(self.request.query_params, 'return_fields')
        if self.action == 'list' and return_fields_param:
            kwargs['return_fields'] = [f.strip() for f in return_fields_param.split(',') if f.strip()]
            kwargs.setdefault('context', self.get_serializer_context())
            return serializers.DynamicGoalSerializer(*args, **kwargs)
        return super().get_serializer(*args, **kwargs)

    def get_queryset(self):
        qs = self.access_policy().scope_queryset(self.request, super().get_queryset()).order_by('sort_order')
        qs = apply_deleted_filter(self.request.query_params, qs)
        qs = apply_created_filter(self.request.query_params, qs)

        if self.action == 'list':
            school_param, _ = get_request_param(self.request.query_params, 'school')
            group_param, _ = get_request_param(self.request.query_params, 'group')
            student_param, _ = get_request_param(self.request.query_params, 'student')
            subject_param, _ = get_request_param(self.request.query_params, 'subject')
            individual_param, _ = get_request_param(self.request.query_params, 'individual')
            return_fields_param, _ = get_request_param(self.request.query_params, 'return_fields')
            include_observations_param, _ = get_request_param(
                self.request.query_params, 'include_observations')

            if (not school_param):
                raise ValidationError(
                    {'error': 'missing-parameter',
                     'message': 'The "school" parameter is required.'})

            if (return_fields_param and include_observations_param):
                raise ValidationError(
                    {'error': 'invalid-parameter',
                     'message': 'The "return_fields" and "include_observations" parameters are mutually exclusive.'})

            qs = qs.filter(school_id=school_param)

            if individual_param == 'only':
                # only individual goals
                qs = qs.filter(student_id__isnull=False, group_id__isnull=True)
            elif individual_param == 'exclude':
                # only group goals
                qs = qs.filter(student_id__isnull=True, group_id__isnull=False)

            if group_param:
                qs = qs.filter(group_id=group_param)

            if student_param:
                # Student can be either the owner of an individual goal or a member of a group goal.
                # Only return goals for students that the requester has access to (per UserAccessPolicy)
                student_filter = Q(student_id=student_param)

                has_access_to_student = UserAccessPolicy().scope_queryset(
                    self.request, models.User.objects.all()
                ).filter(id=student_param).exists()
                if has_access_to_student:
                    student_filter |= Q(
                        group__user_groups__user_id=student_param,
                        group__user_groups__deleted_at__isnull=True)
                qs = qs.filter(student_filter)

            if subject_param:
                # Subject can be either on a individual goal or a group goal
                qs = qs.filter(
                    Q(subject_id=subject_param) |
                    Q(group__subject_id=subject_param)
                )

            if include_observations_param:
                # Prefetch observations with access-policy scoping applied
                self.serializer_class = serializers.GoalWithObservationsSerializer
                from mastery.access_policies.observation import ObservationAccessPolicy
                observation_policy = ObservationAccessPolicy()
                observation_qs = observation_policy.scope_queryset(
                    self.request, models.Observation.objects.all())
                # Filter by student or group
                if student_param:
                    observation_qs = observation_qs.filter(student_id=student_param)
                if group_param:
                    observation_qs = observation_qs.filter(goal__group_id=group_param)
                qs = qs.prefetch_related(
                    Prefetch('observations', queryset=observation_qs, to_attr='prefetched_observations')
                )
                return qs
        # non-list actions (retrieve, create, update, destroy) do not require parameters
        return qs


@extend_schema_view(
    list=extend_schema(
        parameters=[
            DELETED_FILTER_PARAMETER,
            *CREATED_RANGE_PARAMETERS,
        ]
    )
)
class RoleViewSet(FingerprintViewSetMixin, AccessViewSetMixin, viewsets.ModelViewSet):
    queryset = models.Role.objects.all()
    serializer_class = serializers.RoleSerializer
    access_policy = RoleAccessPolicy

    def get_queryset(self):
        qs = self.access_policy().scope_queryset(self.request, super().get_queryset()).order_by('name')
        qs = apply_deleted_filter(self.request.query_params, qs)
        qs = apply_created_filter(self.request.query_params, qs)
        return qs


@extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter(
                name='school',
                description='Filter mastery schemas by School ID',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            *CREATED_RANGE_PARAMETERS,
        ]
    )
)
class MasterySchemaViewSet(FingerprintViewSetMixin, AccessViewSetMixin, viewsets.ModelViewSet):
    queryset = models.MasterySchema.objects.all()
    serializer_class = serializers.MasterySchemaSerializer
    access_policy = MasterySchemaAccessPolicy

    def get_queryset(self):
        qs = self.access_policy().scope_queryset(self.request, super().get_queryset()).order_by('title')
        qs = apply_created_filter(self.request.query_params, qs)

        if self.action == 'list':
            school_param, _ = get_request_param(self.request.query_params, 'school')
            if school_param:
                qs = qs.filter(school_id=school_param)

        return qs


@extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter(
                name='student',
                description='Filter observations by the observed student.',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='created_by',
                description='Filter observations by creator.',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='group',
                description='Filter observations by students who are member of this group. Basis groups will return observations accross subjects. Teaching groups will return observations for the subject of the group.',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='goal',
                description='Filter observations by goal.',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='subject',
                description='Filter observations by subject.',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='from',
                description='Filter observations by when they were created, using ISO format date string. E.g. 2025-12-24 will return observations created on or after December 24st, 2025.',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='to',
                description='Filter observations by when they were created, using ISO format date string. E.g. 2025-12-24 will return observations created on or before December 24st, 2025.',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='school',
                description='Filter observations by goal.school_id',
                required=True,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='limit',
                description='The maximum number of observations to return. Default is no limit.',
                required=False,
                type={'type': 'number'},
                location=OpenApiParameter.QUERY
            ),
            DELETED_FILTER_PARAMETER,
            *CREATED_RANGE_PARAMETERS,
        ]
    )
)
class ObservationViewSet(FingerprintViewSetMixin, AccessViewSetMixin, viewsets.ModelViewSet):
    queryset = models.Observation.objects.all()
    serializer_class = serializers.ObservationSerializer
    access_policy = ObservationAccessPolicy

    def get_queryset(self):
        qs = self.access_policy().scope_queryset(self.request, super().get_queryset()).order_by('-observed_at')
        qs = apply_deleted_filter(self.request.query_params, qs)
        qs = apply_created_filter(self.request.query_params, qs)

        if self.action == 'list':
            student_param, _ = get_request_param(self.request.query_params, 'student')
            creator_param, _ = get_request_param(self.request.query_params, 'created_by')
            goal_param, _ = get_request_param(self.request.query_params, 'goal')
            subject_param, _ = get_request_param(self.request.query_params, 'subject')
            group_param, _ = get_request_param(self.request.query_params, 'group')
            school_param, _ = get_request_param(self.request.query_params, 'school')
            from_param, _ = get_request_param(self.request.query_params, 'from')
            to_param, _ = get_request_param(self.request.query_params, 'to')

            if not school_param:
                raise ValidationError(
                    {'error': 'missing-parameter',
                     'message': 'The "school" parameter is required.'})

            if (not student_param) and (not creator_param) and (not goal_param) and (not group_param) and (not school_param):
                raise ValidationError(
                    {'error': 'missing-parameter',
                     'message': 'At least one of "student", "created_by", "group" or "goal" parameters are required.'})

            qs = qs.filter(goal__school_id=school_param)

            if student_param:
                qs = qs.filter(
                    Q(student_id=student_param)
                )
            if creator_param:
                qs = qs.filter(created_by_id=creator_param)
            if goal_param:
                qs = qs.filter(goal_id=goal_param)
            if subject_param:
                qs = qs.filter(subject_id=subject_param)
            if group_param:
                group = models.Group.objects.filter(
                    id=group_param, deleted_at__isnull=True, is_enabled=True).first()
                if group and group.type == GROUP_TYPE_BASIS:
                    # For basis groups, include observations for student members of the group
                    user_groups = models.UserGroup.objects.filter(
                        group_id=group_param,
                        group__is_enabled=True,
                        group__deleted_at__isnull=True,
                        role__name='student',
                        deleted_at__isnull=True
                    )
                    qs = qs.filter(
                        Q(student_id__in=user_groups.values_list('user_id', flat=True))
                    )
                elif group and group.type == GROUP_TYPE_TEACHING:
                    # For teaching group, include observations which belong to the groups subject (either via goal->group or directly on the observation)
                    group_filter = Q(goal__group__id=group_param)
                    if group.subject_id:
                        group_filter |= Q(subject_id=group.subject_id)
                    qs = qs.filter(group_filter)
            if from_param:
                try:
                    from_date = datetime.fromisoformat(from_param).date()
                except ValueError:
                    raise ValidationError(
                        {'error': 'invalid-parameter',
                         'message': 'Invalid date format for "from" parameter. Use ISO format (YYYY-MM-DD).'})
                qs = qs.filter(observed_at__date__gte=from_date)
            if to_param:
                try:
                    to_date = datetime.fromisoformat(to_param).date()
                except ValueError:
                    raise ValidationError(
                        {'error': 'invalid-parameter',
                         'message': 'Invalid date format for "to" parameter. Use ISO format (YYYY-MM-DD).'})
                qs = qs.filter(observed_at__date__lte=to_date)

        # Apply limit filter after all others
        qs = apply_limit_filter(self.request.query_params, qs)
        return qs


@extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter(
                name='status',
                description='Filter tasks by status',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            *CREATED_RANGE_PARAMETERS,
        ]
    )
)
class DataMaintenanceTaskViewSet(FingerprintViewSetMixin, AccessViewSetMixin, viewsets.ModelViewSet):
    queryset = models.DataMaintenanceTask.objects.all()
    serializer_class = serializers.DataMaintenanceTaskSerializer
    access_policy = DataMaintenanceTaskAccessPolicy

    def get_queryset(self):
        qs = self.access_policy().scope_queryset(self.request, super().get_queryset())
        qs = apply_created_filter(self.request.query_params, qs)

        if self.action == 'list':
            statuts_param, _ = get_request_param(self.request.query_params, 'status')

            if statuts_param:
                qs = qs.filter(statuts=statuts_param)

        # non-list actions (retrieve, create, update, destroy) do not require parameters
        return qs


@extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter(
                name='school',
                description='Filter statuses by school.',
                required=True,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='students',
                description='Filter statuses by students. Comma-separated list of student IDs.',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='subject',
                description='Filter statuses by subject.',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='groups',
                description='Filter statuses by students in groups. Comma-separated list of group IDs.',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='editor',
                description='Filter statuses by users who have created or updated it.',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='category',
                description='Filter statuses by status_category.id.',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='category_name',
                description='Filter statuses by status_category.name.',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            *CREATED_RANGE_PARAMETERS,
        ]
    )
)
class StatusViewSet(FingerprintViewSetMixin, AccessViewSetMixin, viewsets.ModelViewSet):
    queryset = models.Status.objects.all()
    serializer_class = serializers.StatusSerializer
    access_policy = StatusAccessPolicy

    def get_queryset(self):
        qs = self.access_policy().scope_queryset(self.request, super().get_queryset())
        qs = apply_deleted_filter(self.request.query_params, qs)
        qs = apply_created_filter(self.request.query_params, qs)

        if self.action == 'list':
            students_param, _ = get_request_param(self.request.query_params, 'students')
            school_param, _ = get_request_param(self.request.query_params, 'school')
            subject_param, is_subject_set = get_request_param(self.request.query_params, 'subject')
            groups_param, _ = get_request_param(self.request.query_params, 'groups')
            editor_param, _ = get_request_param(self.request.query_params, 'editor')
            category_name_param, _ = get_request_param(self.request.query_params, 'category_name')
            category_param, _ = get_request_param(self.request.query_params, 'category')

            if not school_param:
                raise ValidationError({'error': 'missing-parameter',
                                      'message': 'The "school" parameter is required.'})

            qs = qs.filter(school_id=school_param)

            if students_param:
                student_ids = [student_id.strip() for student_id in students_param.split(',') if student_id]
                if student_ids:
                    qs = qs.filter(student_id__in=student_ids)

            if groups_param:
                group_ids = [group_id.strip() for group_id in groups_param.split(',') if group_id]
                student_ids = models.UserGroup.objects.filter(
                    group_id__in=group_ids, role__name='student', deleted_at__isnull=True).values_list(
                    'user_id', flat=True)
                qs = qs.filter(student_id__in=student_ids)

            if is_subject_set:
                if subject_param:
                    qs = qs.filter(subject_id=subject_param)
                else:
                    qs = qs.filter(subject_id__isnull=True)

            if editor_param:
                qs = qs.filter(Q(created_by_id=editor_param) | Q(updated_by_id=editor_param))

            if category_name_param:
                qs = qs.filter(category__name=category_name_param)

            if category_param:
                qs = qs.filter(category_id=category_param)

        # non-list actions (retrieve, create, update, destroy) do not require parameters
        return qs


@extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter(
                name='school',
                description='Filter statuses by school.',
                required=True,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='name',
                description='Filter statuses by name.',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='open_from',
                description='Filter by open_from timestamp. Only return rows open from this timestamp (ISO 8601 format) e.g. 2025-10-30 or 2025-10-30T14:30:00',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='open_to',
                description='Filter by open_to timestamp. Only return rows open to this timestamp (ISO 8601 format) e.g. 2025-10-30 or 2025-10-30T14:30:00',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            DELETED_FILTER_PARAMETER,
            *CREATED_RANGE_PARAMETERS,
        ]
    )
)
class StatusCategoryViewSet(FingerprintViewSetMixin, AccessViewSetMixin, viewsets.ModelViewSet):
    queryset = models.StatusCategory.objects.all()
    serializer_class = serializers.StatusCategorySerializer
    access_policy = StatusCategoryAccessPolicy

    def get_queryset(self):
        qs = self.access_policy().scope_queryset(self.request, super().get_queryset())
        qs = apply_deleted_filter(self.request.query_params, qs)
        qs = apply_created_filter(self.request.query_params, qs)

        if self.action == 'list':
            school_param, _ = get_request_param(self.request.query_params, 'school')
            name_param, _ = get_request_param(self.request.query_params, 'name')
            open_from_param, _ = get_request_param(self.request.query_params, 'open_from')
            open_to_param, _ = get_request_param(self.request.query_params, 'open_to')

            if not school_param:
                raise ValidationError({'error': 'missing-parameter',
                                      'message': 'The "school" parameter is required.'})

            qs = qs.filter(school_id=school_param)

            if name_param:
                qs = qs.filter(name=name_param)

            if open_from_param:
                qs = qs.filter(open_from__gte=open_from_param)

            if open_to_param:
                qs = qs.filter(open_to__lte=open_to_param)

        # non-list actions (retrieve, create, update, destroy) do not require parameters
        return qs


@extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter(
                name='school',
                description='Filter tag_collections by school.',
                required=True,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name='subject',
                description='Filter tag_collections by subject.',
                required=False,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            DELETED_FILTER_PARAMETER,
            *CREATED_RANGE_PARAMETERS,
        ]
    )
)
class TagCollectionViewSet(FingerprintViewSetMixin, AccessViewSetMixin, viewsets.ModelViewSet):
    queryset = models.TagCollection.objects.all()
    serializer_class = serializers.TagCollectionSerializer
    access_policy = TagCollectionAccessPolicy

    def get_queryset(self):
        qs = self.access_policy().scope_queryset(self.request, super().get_queryset())
        qs = apply_deleted_filter(self.request.query_params, qs)
        qs = apply_created_filter(self.request.query_params, qs)

        if self.action == 'list':
            school_param, _ = get_request_param(self.request.query_params, 'school')
            subject_param, _ = get_request_param(self.request.query_params, 'subject')

            if not school_param:
                raise ValidationError({'error': 'missing-parameter',
                                      'message': 'The "school" parameter is required.'})

            qs = qs.filter(school_id=school_param)

            if subject_param:
                qs = qs.filter(subject_id=subject_param)

        # non-list actions (retrieve, create, update, destroy) do not require parameters
        return qs


@extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter(
                name='school',
                description='Filter title_collections by school.',
                required=True,
                type={'type': 'string'},
                location=OpenApiParameter.QUERY
            ),
            DELETED_FILTER_PARAMETER,
            *CREATED_RANGE_PARAMETERS,
        ]
    )
)
class TitleCollectionViewSet(FingerprintViewSetMixin, AccessViewSetMixin, viewsets.ModelViewSet):
    queryset = models.TitleCollection.objects.all()
    serializer_class = serializers.TitleCollectionSerializer
    access_policy = TitleCollectionAccessPolicy

    def get_queryset(self):
        qs = self.access_policy().scope_queryset(self.request, super().get_queryset())
        qs = apply_deleted_filter(self.request.query_params, qs)
        qs = apply_created_filter(self.request.query_params, qs)

        if self.action == 'list':
            school_param, _ = get_request_param(self.request.query_params, 'school')

            if not school_param:
                raise ValidationError({'error': 'missing-parameter',
                                      'message': 'The "school" parameter is required.'})

            qs = qs.filter(school_id=school_param)

        # non-list actions (retrieve, create, update, destroy) do not require parameters
        return qs
