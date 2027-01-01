// ============================================================================
// API contract types — mirror the FastAPI/pydantic models exactly.
// Source of truth: backend/models.py
// ============================================================================

export interface Country {
  id: number
  name: string
  flag_url: string | null
}

export interface League {
  id: number
  name: string
  country?: Country | null
  logo_url: string | null
}

export interface Club {
  id: number
  name: string
  league?: League | null
  logo_url: string | null
}

export interface AlternateRole {
  role: string
  npxg_per_90_percentile: number | null
  shots_per_90_percentile: number | null
  shots_on_target_per_90_percentile: number | null
  headed_shots_per_90_percentile: number | null
  xa_per_90_percentile: number | null
  successful_passes_per_90_percentile: number | null
  successful_pass_rate_percentile: number | null
  accurate_long_balls_per_90_percentile: number | null
  accurate_long_balls_rate_percentile: number | null
  chances_created_per_90_percentile: number | null
  big_chances_created_per_90_percentile: number | null
  successful_crosses_per_90_percentile: number | null
  successful_cross_rate_percentile: number | null
  successful_dribbles_per_90_percentile: number | null
  successful_dribble_rate_percentile: number | null
  duels_won_per_90_percentile: number | null
  duel_success_rate_percentile: number | null
  aerial_duels_won_per_90_percentile: number | null
  aerial_duel_success_rate_percentile: number | null
  touches_per_90_percentile: number | null
  opposition_box_touches_per_90_percentile: number | null
  dispossessed_per_90_percentile: number | null
  fouls_won_per_90_percentile: number | null
  defcon_per_90_percentile: number | null
  tackles_per_90_percentile: number | null
  interceptions_per_90_percentile: number | null
  blocks_per_90_percentile: number | null
  fouls_committed_per_90_percentile: number | null
  recoveries_per_90_percentile: number | null
  possession_won_final_third_per_90_percentile: number | null
  dribbled_past_per_90_percentile: number | null
  clearances_per_90_percentile: number | null
  goals_per_90_percentile: number | null
  xg_per_90_percentile: number | null
  xgot_per_90_percentile: number | null
  penalty_goals_per_90_percentile: number | null
  penalties_won_per_90_percentile: number | null
  assists_per_90_percentile: number | null
  line_breaking_passes_per_90_percentile: number | null
  clean_sheets_per_90_percentile: number | null
  goals_conceded_on_pitch_per_90_percentile: number | null
  xg_against_on_pitch_per_90_percentile: number | null
  yellow_cards_per_90_percentile: number | null
  red_cards_per_90_percentile: number | null
  penalties_conceded_per_90_percentile: number | null
  npxg_percentile: number | null
  shots_percentile: number | null
  shots_on_target_percentile: number | null
  headed_shots_percentile: number | null
  xa_percentile: number | null
  successful_passes_percentile: number | null
  accurate_long_balls_percentile: number | null
  chances_created_percentile: number | null
  big_chances_created_percentile: number | null
  successful_crosses_percentile: number | null
  successful_dribbles_percentile: number | null
  duels_won_percentile: number | null
  aerial_duels_won_percentile: number | null
  touches_percentile: number | null
  opposition_box_touches_percentile: number | null
  dispossessed_percentile: number | null
  fouls_won_percentile: number | null
  defcon_percentile: number | null
  tackles_percentile: number | null
  interceptions_percentile: number | null
  blocks_percentile: number | null
  fouls_committed_percentile: number | null
  recoveries_percentile: number | null
  possession_won_final_third_percentile: number | null
  dribbled_past_percentile: number | null
  clearances_percentile: number | null
  goals_percentile: number | null
  xg_percentile: number | null
  xgot_percentile: number | null
  penalty_goals_percentile: number | null
  penalties_won_percentile: number | null
  assists_percentile: number | null
  line_breaking_passes_percentile: number | null
  clean_sheets_percentile: number | null
  goals_conceded_on_pitch_percentile: number | null
  xg_against_on_pitch_percentile: number | null
  yellow_cards_percentile: number | null
  red_cards_percentile: number | null
  penalties_conceded_percentile: number | null
}

export interface PlayerSummary {
  id: number
  name: string
  country: Country | null
  category: string | null
  role: string | null
  main_position: string | null
  alternate_positions: string[]
  alternate_roles: AlternateRole[]
  age: number | null
  club: Club | null
  photo_url: string | null
  current_market_value_eur: number | null
  // Raw per-90 stats
  minutes_played: number | null
  npxg_per90: number | null
  shots_per90: number | null
  shots_on_target_per90: number | null
  headed_shots_per90: number | null
  xa_per90: number | null
  successful_passes_per90: number | null
  successful_pass_rate: number | null
  accurate_long_balls_per90: number | null
  accurate_long_balls_rate: number | null
  chances_created_per90: number | null
  big_chances_created_per90: number | null
  successful_crosses_per90: number | null
  successful_cross_rate: number | null
  successful_dribbles_per90: number | null
  successful_dribble_rate: number | null
  duels_won_per90: number | null
  duel_success_rate: number | null
  aerial_duels_won_per90: number | null
  aerial_duel_success_rate: number | null
  touches_per90: number | null
  opposition_box_touches_per90: number | null
  dispossessed_per90: number | null
  fouls_won_per90: number | null
  defcon_per90: number | null
  tackles_per90: number | null
  interceptions_per90: number | null
  blocks_per90: number | null
  fouls_committed_per90: number | null
  recoveries_per90: number | null
  possession_won_final_third_per90: number | null
  dribbled_past_per90: number | null
  clearances_per90: number | null
  goals_per90: number | null
  xg_per90: number | null
  xgot_per90: number | null
  penalty_goals_per90: number | null
  penalties_won_per90: number | null
  assists_per90: number | null
  line_breaking_passes_per90: number | null
  clean_sheets_per90: number | null
  goals_conceded_on_pitch_per90: number | null
  xg_against_on_pitch_per90: number | null
  yellow_cards_per90: number | null
  red_cards_per90: number | null
  penalties_conceded_per90: number | null
  // Primary role per-90 percentiles
  npxg_per_90_percentile: number | null
  shots_per_90_percentile: number | null
  shots_on_target_per_90_percentile: number | null
  headed_shots_per_90_percentile: number | null
  xa_per_90_percentile: number | null
  successful_passes_per_90_percentile: number | null
  successful_pass_rate_percentile: number | null
  accurate_long_balls_per_90_percentile: number | null
  accurate_long_balls_rate_percentile: number | null
  chances_created_per_90_percentile: number | null
  big_chances_created_per_90_percentile: number | null
  successful_crosses_per_90_percentile: number | null
  successful_cross_rate_percentile: number | null
  successful_dribbles_per_90_percentile: number | null
  successful_dribble_rate_percentile: number | null
  duels_won_per_90_percentile: number | null
  duel_success_rate_percentile: number | null
  aerial_duels_won_per_90_percentile: number | null
  aerial_duel_success_rate_percentile: number | null
  touches_per_90_percentile: number | null
  opposition_box_touches_per_90_percentile: number | null
  dispossessed_per_90_percentile: number | null
  fouls_won_per_90_percentile: number | null
  defcon_per_90_percentile: number | null
  tackles_per_90_percentile: number | null
  interceptions_per_90_percentile: number | null
  blocks_per_90_percentile: number | null
  fouls_committed_per_90_percentile: number | null
  recoveries_per_90_percentile: number | null
  possession_won_final_third_per_90_percentile: number | null
  dribbled_past_per_90_percentile: number | null
  clearances_per_90_percentile: number | null
  goals_per_90_percentile: number | null
  xg_per_90_percentile: number | null
  xgot_per_90_percentile: number | null
  penalty_goals_per_90_percentile: number | null
  penalties_won_per_90_percentile: number | null
  assists_per_90_percentile: number | null
  line_breaking_passes_per_90_percentile: number | null
  clean_sheets_per_90_percentile: number | null
  goals_conceded_on_pitch_per_90_percentile: number | null
  xg_against_on_pitch_per_90_percentile: number | null
  yellow_cards_per_90_percentile: number | null
  red_cards_per_90_percentile: number | null
  penalties_conceded_per_90_percentile: number | null
  // Primary role total percentiles
  npxg_percentile: number | null
  shots_percentile: number | null
  shots_on_target_percentile: number | null
  headed_shots_percentile: number | null
  xa_percentile: number | null
  successful_passes_percentile: number | null
  accurate_long_balls_percentile: number | null
  chances_created_percentile: number | null
  big_chances_created_percentile: number | null
  successful_crosses_percentile: number | null
  successful_dribbles_percentile: number | null
  duels_won_percentile: number | null
  aerial_duels_won_percentile: number | null
  touches_percentile: number | null
  opposition_box_touches_percentile: number | null
  dispossessed_percentile: number | null
  fouls_won_percentile: number | null
  defcon_percentile: number | null
  tackles_percentile: number | null
  interceptions_percentile: number | null
  blocks_percentile: number | null
  fouls_committed_percentile: number | null
  recoveries_percentile: number | null
  possession_won_final_third_percentile: number | null
  dribbled_past_percentile: number | null
  clearances_percentile: number | null
  goals_percentile: number | null
  xg_percentile: number | null
  xgot_percentile: number | null
  penalty_goals_percentile: number | null
  penalties_won_percentile: number | null
  assists_percentile: number | null
  line_breaking_passes_percentile: number | null
  clean_sheets_percentile: number | null
  goals_conceded_on_pitch_percentile: number | null
  xg_against_on_pitch_percentile: number | null
  yellow_cards_percentile: number | null
  red_cards_percentile: number | null
  penalties_conceded_percentile: number | null
  umap_x: number | null
  umap_y: number | null
}

export interface PlayerDetail extends PlayerSummary {
  date_of_birth: string | null
  preferred_foot: string | null
  height_cm: number | null
  matches: number | null
  starts: number | null
  rating: number | null
  contract_end: string | null
  joined: string | null
  last_contract_extension: string | null
  market_value_date: string | null
}

export interface SimilarPlayer {
  player: PlayerSummary
  similarity_score: number
}

/** Broad player role — drives colour-coding and the category segmented control. */
export type Category = 'Attack' | 'Midfield' | 'Defender'

const STAT_KEYS = [
  'npxg_per90', 'shots_per90', 'shots_on_target_per90', 'headed_shots_per90',
  'xa_per90', 'chances_created_per90', 'big_chances_created_per90',
  'successful_crosses_per90', 'successful_cross_rate', 'opposition_box_touches_per90',
  'successful_passes_per90', 'successful_pass_rate',
  'accurate_long_balls_per90', 'accurate_long_balls_rate',
  'successful_dribbles_per90', 'successful_dribble_rate',
  'touches_per90', 'dispossessed_per90', 'fouls_won_per90',
  'duels_won_per90', 'duel_success_rate',
  'aerial_duels_won_per90', 'aerial_duel_success_rate',
  'tackles_per90', 'interceptions_per90', 'blocks_per90',
  'clearances_per90', 'recoveries_per90',
  'possession_won_final_third_per90', 'dribbled_past_per90',
  'fouls_committed_per90', 'defcon_per90',
  'goals_per90', 'xg_per90', 'xgot_per90',
  'penalty_goals_per90', 'penalties_won_per90', 'assists_per90',
  'line_breaking_passes_per90', 'clean_sheets_per90', 'goals_conceded_on_pitch_per90',
  'xg_against_on_pitch_per90', 'yellow_cards_per90', 'red_cards_per90',
  'penalties_conceded_per90',
] as const

export type MetricKey = typeof STAT_KEYS[number]

export interface MetricMeta {
  key: MetricKey
  label: string
  short: string
  isPercent: boolean
  unit: string
}
