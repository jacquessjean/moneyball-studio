import type { PlayerSummary } from '@/api/types'

/**
 * All percentile field names that exist on both PlayerSummary and AlternateRole.
 * When the user selects a different role, we swap these fields from the
 * matching AlternateRole's values onto the player object.
 */
const PCT_FIELDS = [
  'npxg_per_90_percentile', 'shots_per_90_percentile', 'shots_on_target_per_90_percentile',
  'headed_shots_per_90_percentile', 'xa_per_90_percentile',
  'successful_passes_per_90_percentile', 'successful_pass_rate_percentile',
  'accurate_long_balls_per_90_percentile', 'accurate_long_balls_rate_percentile',
  'chances_created_per_90_percentile', 'big_chances_created_per_90_percentile',
  'successful_crosses_per_90_percentile', 'successful_cross_rate_percentile',
  'successful_dribbles_per_90_percentile', 'successful_dribble_rate_percentile',
  'duels_won_per_90_percentile', 'duel_success_rate_percentile',
  'aerial_duels_won_per_90_percentile', 'aerial_duel_success_rate_percentile',
  'touches_per_90_percentile', 'opposition_box_touches_per_90_percentile',
  'dispossessed_per_90_percentile', 'fouls_won_per_90_percentile',
  'defcon_per_90_percentile', 'tackles_per_90_percentile',
  'interceptions_per_90_percentile', 'blocks_per_90_percentile',
  'fouls_committed_per_90_percentile', 'recoveries_per_90_percentile',
  'possession_won_final_third_per_90_percentile', 'dribbled_past_per_90_percentile',
  'clearances_per_90_percentile',
  'npxg_percentile', 'shots_percentile', 'shots_on_target_percentile',
  'headed_shots_percentile', 'xa_percentile',
  'successful_passes_percentile', 'accurate_long_balls_percentile',
  'chances_created_percentile', 'big_chances_created_percentile',
  'successful_crosses_percentile', 'successful_dribbles_percentile',
  'duels_won_percentile', 'aerial_duels_won_percentile',
  'touches_percentile', 'opposition_box_touches_percentile',
  'dispossessed_percentile', 'fouls_won_percentile', 'defcon_percentile',
  'tackles_percentile', 'interceptions_percentile', 'blocks_percentile',
  'fouls_committed_percentile', 'recoveries_percentile',
  'possession_won_final_third_percentile', 'dribbled_past_percentile',
  'clearances_percentile',
  'goals_per_90_percentile', 'xg_per_90_percentile',
  'xgot_per_90_percentile', 'penalty_goals_per_90_percentile',
  'penalties_won_per_90_percentile', 'assists_per_90_percentile',
  'line_breaking_passes_per_90_percentile', 'clean_sheets_per_90_percentile',
  'goals_conceded_on_pitch_per_90_percentile', 'xg_against_on_pitch_per_90_percentile',
  'yellow_cards_per_90_percentile', 'red_cards_per_90_percentile',
  'penalties_conceded_per_90_percentile', 'goals_percentile',
  'xg_percentile', 'xgot_percentile',
  'penalty_goals_percentile', 'penalties_won_percentile',
  'assists_percentile', 'line_breaking_passes_percentile',
  'clean_sheets_percentile', 'goals_conceded_on_pitch_percentile',
  'xg_against_on_pitch_percentile', 'yellow_cards_percentile',
  'red_cards_percentile', 'penalties_conceded_percentile',
] as const

/** Role name of the player's primary role. */
export function primaryRoleName(player: PlayerSummary): string | null {
  return player.role ?? null
}

/**
 * Return the player with percentile fields overridden to match `selectedRole`.
 * If `selectedRole` is the primary role or null, the original player is returned unchanged.
 */
export function resolvePlayerPercentiles(
  player: PlayerSummary,
  selectedRole: string | null,
): PlayerSummary {
  if (!selectedRole || selectedRole === player.role) return player

  const alt = player.alternate_roles.find((a) => a.role === selectedRole)
  if (!alt) return player

  const patched = { ...player }
  for (const field of PCT_FIELDS) {
    const val = (alt as unknown as Record<string, unknown>)[field]
    ;(patched as Record<string, unknown>)[field] = val ?? null
  }
  return patched
}

/** All available roles for a player (primary first). */
export function availableRoles(player: PlayerSummary): string[] {
  const roles: string[] = []
  if (player.role) roles.push(player.role)
  for (const a of player.alternate_roles) {
    if (!roles.includes(a.role)) roles.push(a.role)
  }
  return roles
}
