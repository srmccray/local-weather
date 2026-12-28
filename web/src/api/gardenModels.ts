/** garden.json (TASK-0082, TASK-0083) and planner.json (TASK-0084) shapes. */

export type PlannerWindow = {
  start: string;
  end: string;
  hours: number;
  ends_because: string | null;
};

export type PlannerActivity = {
  name: string;
  label: string;
  min_hours: number;
  windows: PlannerWindow[];
  none_because: string | null;
};

export type Planner = { activities: PlannerActivity[]; horizon: string | null };

export type Garden = {
  gdd: {
    base_f: number;
    cap_f: number;
    since: string;
    total_f: number;
    normal_f: number | null;
    days: number;
    missing: number;
  };
  chill: {
    threshold_f: number;
    since: string;
    hours: number;
    estimated: number;
    through: string | null;
  };
  soil: {
    depth_cm: number;
    now_c: number | null;
    days: { date: string; mean_c: number | null }[];
  } | null;
};
