export const SUBJECTS_ALLOWED_ALL = 'all'
export const SUBJECTS_ALLOWED_CUSTOM = 'only-custom'
export const SUBJECTS_ALLOWED_FEIDE = 'only-feide'
export const NONE_FIELD_VALUE = '__none__'
export const GROUP_TYPE_BASIS = 'basis'
export const GROUP_TYPE_TEACHING = 'teaching'

// Mastery missing reasons
export const MISSING_REASON_NO_OBSERVATIONS = 'no-observations'
export const MISSING_REASON_NO_GOALS = 'no-goals'

// Maintenance task states
export const TASK_STATES: Record<string, string> = {
  pending: 'secondary',
  running: 'secondary',
  finished: 'success',
  failed: 'danger',
}

// Trend colors
export const increasingColor = 'var(--bs-success)'
export const flatColor = 'var(--bs-warning)'
export const decreasingColor = 'var(--bs-danger)'

export const PUBLIC_PATHS = ['', 'about']
export const STUDENT_PATHS = PUBLIC_PATHS.concat(['groups', 'profile', 'statuses'])
export const TEACHER_PATHS = PUBLIC_PATHS.concat(['groups', 'profile', 'statuses'])
export const RESTRICTED_PATHS = PUBLIC_PATHS.concat([
  'groups',
  'profile',
  'statuses',
  'students',
  'admin',
])

export enum CookieConsent {
  ALL = 'all',
  NECESSARY = 'only-necessary',
}

export enum USER_ROLES {
  STUDENT = 'student',
  TEACHER = 'teacher',
  STAFF = 'staff',
  INSPECTOR = 'inspector',
  ADMIN = 'admin',
  SUPERADMIN = 'superadmin',
}

export enum MASTERY_BADGE_VARIANTS {
  NONE = 'none',
  BEEHIVE = 'beehive',
  TRIANGLE = 'triangle',
  CIRCLE = 'circle',
  SMILEY = 'smiley',
}

// Options for filtering groups by date validity
export enum GROUP_VALIDITY_OPTIONS {
  INCLUDE = 'include',
  ONLY = 'only',
  EXCLUDE = 'exclude',
}

// Options for filtering groups by deleted
export enum GROUP_DELETED_OPTIONS {
  INCLUDE = 'include',
  ONLY = 'only',
  EXCLUDE = 'exclude',
}

// Options for filtering groups by enabled
export enum GROUP_ENABLED_OPTIONS {
  INCLUDE = 'include',
  ONLY = 'only',
  EXCLUDE = 'exclude',
}

export enum SUBJECT_OWNERSHIP_OPTIONS {
  ANY = 'any',
  ONLY_GLOBAL = 'only-global',
  ONLY_SCHOOL_OWNED = 'only-school-owned',
}

export enum STATUS_CATEGORY_OPTIONS {
  MIDYEAR = 'midyear',
  ENDYEAR = 'endyear',
  AT_RISK = 'at-risk',
}

export enum VALUE_INPUT_VARIANT {
  SLIDER_HORIZONTAL = 'sliderHorizontal',
  SLIDER_HORIZONTAL_ARROW = 'sliderHorizontalArrow',
  SLIDER_HORIZONTAL_STAIRS = 'sliderHorizontalStairs',
  SLIDER_VERTICAL = 'sliderVertical',
  SLIDER_VERTICAL_STAIRS = 'sliderVerticalStairs',
  SLIDER_GIRAFFE = 'sliderGiraffe',
  STARS_HORIZONTAL = 'starsHorizontal',
  TOGGLE_HORIZONTAL = 'toggleHorizontal',
  TOGGLE_HORIZONTAL_COMIC = 'toggleHorizontalComic',
}

export const VALUE_INPUT_VARIANTS = Object.values(VALUE_INPUT_VARIANT)

export const VALUE_INPUT_ORIENTATION: Record<VALUE_INPUT_VARIANT, 'horizontal' | 'vertical'> = {
  [VALUE_INPUT_VARIANT.SLIDER_HORIZONTAL]: 'horizontal',
  [VALUE_INPUT_VARIANT.SLIDER_HORIZONTAL_ARROW]: 'horizontal',
  [VALUE_INPUT_VARIANT.SLIDER_HORIZONTAL_STAIRS]: 'horizontal',
  [VALUE_INPUT_VARIANT.SLIDER_VERTICAL]: 'vertical',
  [VALUE_INPUT_VARIANT.SLIDER_VERTICAL_STAIRS]: 'vertical',
  [VALUE_INPUT_VARIANT.SLIDER_GIRAFFE]: 'vertical',
  [VALUE_INPUT_VARIANT.STARS_HORIZONTAL]: 'horizontal',
  [VALUE_INPUT_VARIANT.TOGGLE_HORIZONTAL]: 'horizontal',
  [VALUE_INPUT_VARIANT.TOGGLE_HORIZONTAL_COMIC]: 'horizontal',
}
