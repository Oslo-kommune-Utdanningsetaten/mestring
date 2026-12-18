import { USER_ROLES, VALUE_INPUT_VARIANTS } from '../utils/constants'
import type { StatusType } from '../generated/types.gen'

// Data structure types which only exist in the frontend
export type deploymentEnvironment = 'localhost' | 'development' | 'production'

export type UserRoleType = (typeof USER_ROLES)[keyof typeof USER_ROLES]

export type MasteryData = {
  mastery: number
  trend: number
  observationValues: number[]
  goalsCount?: number
}

// Data per student: mastery and observation counts by subject
export type MasteryState = {
  mastery?: MasteryData
  missingReason?: typeof MISSING_REASON_NO_OBSERVATIONS | typeof MISSING_REASON_NO_GOALS
}

export type AppData = {
  subjects: SubjectType[]
  currentSchool: SchoolType | null
  currentUser: BasicUserType | null
  masterySchemas: MasterySchemaType[]
  statusCategories: StatusCategoryType[]
  roles: RoleType[]
  defaultMasterySchema?: MasterySchemaType | null
}

export type HasUserAccessToFeatureOptions = {
  subjectId?: string
  studentId?: string
  goalStudentId?: string | null
  studentGroupIds?: string[]
  groupId?: string | null
  createdById?: string
}

export type ObservationWithTagsArray = ObservationType & {
  tags?: string[] | undefined
}

export type GoalDecorated = GoalType & {
  masteryData?: MasteryData | null
  observations?: ObservationType[]
}

export type GoalWithObservations = GoalType & { observations?: ObservationType[] }

export type UserDecorated = UserType & {
  allGroups?: GroupType[]
  teacherGroups?: GroupType[]
  studentGroups?: GroupType[]
  userGroups?: NestedUserGroupType[]
  userSchools?: NestedUserSchoolType[]
  schools?: SchoolType[]
  isSchoolAdmin?: boolean
  isSchoolInspector?: boolean
  isSuperadmin?: boolean
  roles: UserRoleType[]
}

export type MasteryConfigLevel = {
  minValue: number
  maxValue: number
  color: string
  title: string
}

export type MasterySchemaConfig = {
  levels: MasteryConfigLevel[]
  inputIncrement: number
  valueInput: (typeof VALUE_INPUT_VARIANTS)[number]
  flatTrendThreshold: number
  isIncrementIndicatorEnabled?: boolean
  isMasteryValueVisible?: boolean
  isMasteryValueInputEnabled?: boolean
  isSubjectTagsEnabled?: boolean
  isMasteryDescriptionInputEnabled?: boolean
  isFeedforwardInputEnabled?: boolean
}

export type MasterySchemaWithConfig = MasterySchemaType & {
  config?: MasterySchemaConfig
}

export type StatusTitleInput = Pick<StatusType, 'beginAt' | 'endAt'>

export type SchoolImportStatus = {
  groups: {
    fetchedCount: number | undefined
    fetchedAt: string | undefined
    dbCount: number | undefined
    diff: number | undefined
  }
  users: {
    fetchedCount: number | undefined
    fetchedAt: string | undefined
    dbCount: number | undefined
    diff: number | undefined
  }
  memberships: {
    fetchedCount: number | undefined
    fetchedAt: string | undefined
    dbCount: number | undefined
    diff: number | undefined
  }
  lastImportAt: string | undefined
  lastCleanupAt: string | undefined
}
