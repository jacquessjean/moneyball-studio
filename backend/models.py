from pydantic import BaseModel, Field
from typing import Optional

class Country(BaseModel):
    id: int
    name: str
    flag_url: Optional[str] = None

class League(BaseModel):
    id: int
    name: str
    country: Optional[Country] = None
    logo_url: Optional[str] = None

class Club(BaseModel):
    id: int
    name: str
    league: Optional[League] = None
    logo_url: Optional[str] = None

class AlternateRole(BaseModel):
    role: str
    npxg_per_90_percentile: Optional[float] = None
    shots_per_90_percentile: Optional[float] = None
    shots_on_target_per_90_percentile: Optional[float] = None
    headed_shots_per_90_percentile: Optional[float] = None
    xa_per_90_percentile: Optional[float] = None
    successful_passes_per_90_percentile: Optional[float] = None
    successful_pass_rate_percentile: Optional[float] = None
    accurate_long_balls_per_90_percentile: Optional[float] = None
    accurate_long_balls_rate_percentile: Optional[float] = None
    chances_created_per_90_percentile: Optional[float] = None
    big_chances_created_per_90_percentile: Optional[float] = None
    successful_crosses_per_90_percentile: Optional[float] = None
    successful_cross_rate_percentile: Optional[float] = None
    successful_dribbles_per_90_percentile: Optional[float] = None
    successful_dribble_rate_percentile: Optional[float] = None
    duels_won_per_90_percentile: Optional[float] = None
    duel_success_rate_percentile: Optional[float] = None
    aerial_duels_won_per_90_percentile: Optional[float] = None
    aerial_duel_success_rate_percentile: Optional[float] = None
    touches_per_90_percentile: Optional[float] = None
    opposition_box_touches_per_90_percentile: Optional[float] = None
    dispossessed_per_90_percentile: Optional[float] = None
    fouls_won_per_90_percentile: Optional[float] = None
    defcon_per_90_percentile: Optional[float] = None
    tackles_per_90_percentile: Optional[float] = None
    interceptions_per_90_percentile: Optional[float] = None
    blocks_per_90_percentile: Optional[float] = None
    fouls_committed_per_90_percentile: Optional[float] = None
    recoveries_per_90_percentile: Optional[float] = None
    possession_won_final_third_per_90_percentile: Optional[float] = None
    dribbled_past_per_90_percentile: Optional[float] = None
    clearances_per_90_percentile: Optional[float] = None
    goals_per_90_percentile: Optional[float] = None
    xg_per_90_percentile: Optional[float] = None
    xgot_per_90_percentile: Optional[float] = None
    penalty_goals_per_90_percentile: Optional[float] = None
    penalties_won_per_90_percentile: Optional[float] = None
    assists_per_90_percentile: Optional[float] = None
    line_breaking_passes_per_90_percentile: Optional[float] = None
    clean_sheets_per_90_percentile: Optional[float] = None
    goals_conceded_on_pitch_per_90_percentile: Optional[float] = None
    xg_against_on_pitch_per_90_percentile: Optional[float] = None
    yellow_cards_per_90_percentile: Optional[float] = None
    red_cards_per_90_percentile: Optional[float] = None
    penalties_conceded_per_90_percentile: Optional[float] = None
    npxg_percentile: Optional[float] = None
    shots_percentile: Optional[float] = None
    shots_on_target_percentile: Optional[float] = None
    headed_shots_percentile: Optional[float] = None
    xa_percentile: Optional[float] = None
    successful_passes_percentile: Optional[float] = None
    accurate_long_balls_percentile: Optional[float] = None
    chances_created_percentile: Optional[float] = None
    big_chances_created_percentile: Optional[float] = None
    successful_crosses_percentile: Optional[float] = None
    successful_dribbles_percentile: Optional[float] = None
    duels_won_percentile: Optional[float] = None
    aerial_duels_won_percentile: Optional[float] = None
    touches_percentile: Optional[float] = None
    opposition_box_touches_percentile: Optional[float] = None
    dispossessed_percentile: Optional[float] = None
    fouls_won_percentile: Optional[float] = None
    defcon_percentile: Optional[float] = None
    tackles_percentile: Optional[float] = None
    interceptions_percentile: Optional[float] = None
    blocks_percentile: Optional[float] = None
    fouls_committed_percentile: Optional[float] = None
    recoveries_percentile: Optional[float] = None
    possession_won_final_third_percentile: Optional[float] = None
    dribbled_past_percentile: Optional[float] = None
    clearances_percentile: Optional[float] = None
    goals_percentile: Optional[float] = None
    xg_percentile: Optional[float] = None
    xgot_percentile: Optional[float] = None
    penalty_goals_percentile: Optional[float] = None
    penalties_won_percentile: Optional[float] = None
    assists_percentile: Optional[float] = None
    line_breaking_passes_percentile: Optional[float] = None
    clean_sheets_percentile: Optional[float] = None
    goals_conceded_on_pitch_percentile: Optional[float] = None
    xg_against_on_pitch_percentile: Optional[float] = None
    yellow_cards_percentile: Optional[float] = None
    red_cards_percentile: Optional[float] = None
    penalties_conceded_percentile: Optional[float] = None

class PlayerSummary(BaseModel):
    id: int
    name: str
    country: Optional[Country] = None
    category: Optional[str] = None
    role: Optional[str] = None
    main_position: Optional[str] = None
    alternate_positions: list[str] = Field(default_factory=list)
    alternate_roles: list[AlternateRole] = Field(default_factory=list)
    age: Optional[int] = None
    club: Optional[Club] = None
    photo_url: Optional[str] = None
    current_market_value_eur: Optional[int] = None
    # Raw per-90 stats
    minutes_played: Optional[int] = None
    npxg_per90: Optional[float] = None
    shots_per90: Optional[float] = None
    shots_on_target_per90: Optional[float] = None
    headed_shots_per90: Optional[float] = None
    xa_per90: Optional[float] = None
    successful_passes_per90: Optional[float] = None
    successful_pass_rate: Optional[float] = None
    accurate_long_balls_per90: Optional[float] = None
    accurate_long_balls_rate: Optional[float] = None
    chances_created_per90: Optional[float] = None
    big_chances_created_per90: Optional[float] = None
    successful_crosses_per90: Optional[float] = None
    successful_cross_rate: Optional[float] = None
    successful_dribbles_per90: Optional[float] = None
    successful_dribble_rate: Optional[float] = None
    duels_won_per90: Optional[float] = None
    duel_success_rate: Optional[float] = None
    aerial_duels_won_per90: Optional[float] = None
    aerial_duel_success_rate: Optional[float] = None
    touches_per90: Optional[float] = None
    opposition_box_touches_per90: Optional[float] = None
    dispossessed_per90: Optional[float] = None
    fouls_won_per90: Optional[float] = None
    defcon_per90: Optional[float] = None
    tackles_per90: Optional[float] = None
    interceptions_per90: Optional[float] = None
    blocks_per90: Optional[float] = None
    fouls_committed_per90: Optional[float] = None
    recoveries_per90: Optional[float] = None
    possession_won_final_third_per90: Optional[float] = None
    dribbled_past_per90: Optional[float] = None
    clearances_per90: Optional[float] = None
    goals_per90: Optional[float] = None
    xg_per90: Optional[float] = None
    xgot_per90: Optional[float] = None
    penalty_goals_per90: Optional[float] = None
    penalties_won_per90: Optional[float] = None
    assists_per90: Optional[float] = None
    line_breaking_passes_per90: Optional[float] = None
    clean_sheets_per90: Optional[float] = None
    goals_conceded_on_pitch_per90: Optional[float] = None
    xg_against_on_pitch_per90: Optional[float] = None
    yellow_cards_per90: Optional[float] = None
    red_cards_per90: Optional[float] = None
    penalties_conceded_per90: Optional[float] = None
    # Primary role per-90 percentiles
    npxg_per_90_percentile: Optional[float] = None
    shots_per_90_percentile: Optional[float] = None
    shots_on_target_per_90_percentile: Optional[float] = None
    headed_shots_per_90_percentile: Optional[float] = None
    xa_per_90_percentile: Optional[float] = None
    successful_passes_per_90_percentile: Optional[float] = None
    successful_pass_rate_percentile: Optional[float] = None
    accurate_long_balls_per_90_percentile: Optional[float] = None
    accurate_long_balls_rate_percentile: Optional[float] = None
    chances_created_per_90_percentile: Optional[float] = None
    big_chances_created_per_90_percentile: Optional[float] = None
    successful_crosses_per_90_percentile: Optional[float] = None
    successful_cross_rate_percentile: Optional[float] = None
    successful_dribbles_per_90_percentile: Optional[float] = None
    successful_dribble_rate_percentile: Optional[float] = None
    duels_won_per_90_percentile: Optional[float] = None
    duel_success_rate_percentile: Optional[float] = None
    aerial_duels_won_per_90_percentile: Optional[float] = None
    aerial_duel_success_rate_percentile: Optional[float] = None
    touches_per_90_percentile: Optional[float] = None
    opposition_box_touches_per_90_percentile: Optional[float] = None
    dispossessed_per_90_percentile: Optional[float] = None
    fouls_won_per_90_percentile: Optional[float] = None
    defcon_per_90_percentile: Optional[float] = None
    tackles_per_90_percentile: Optional[float] = None
    interceptions_per_90_percentile: Optional[float] = None
    blocks_per_90_percentile: Optional[float] = None
    fouls_committed_per_90_percentile: Optional[float] = None
    recoveries_per_90_percentile: Optional[float] = None
    possession_won_final_third_per_90_percentile: Optional[float] = None
    dribbled_past_per_90_percentile: Optional[float] = None
    clearances_per_90_percentile: Optional[float] = None
    goals_per_90_percentile: Optional[float] = None
    xg_per_90_percentile: Optional[float] = None
    xgot_per_90_percentile: Optional[float] = None
    penalty_goals_per_90_percentile: Optional[float] = None
    penalties_won_per_90_percentile: Optional[float] = None
    assists_per_90_percentile: Optional[float] = None
    line_breaking_passes_per_90_percentile: Optional[float] = None
    clean_sheets_per_90_percentile: Optional[float] = None
    goals_conceded_on_pitch_per_90_percentile: Optional[float] = None
    xg_against_on_pitch_per_90_percentile: Optional[float] = None
    yellow_cards_per_90_percentile: Optional[float] = None
    red_cards_per_90_percentile: Optional[float] = None
    penalties_conceded_per_90_percentile: Optional[float] = None
    # Primary role total percentiles
    npxg_percentile: Optional[float] = None
    shots_percentile: Optional[float] = None
    shots_on_target_percentile: Optional[float] = None
    headed_shots_percentile: Optional[float] = None
    xa_percentile: Optional[float] = None
    successful_passes_percentile: Optional[float] = None
    accurate_long_balls_percentile: Optional[float] = None
    chances_created_percentile: Optional[float] = None
    big_chances_created_percentile: Optional[float] = None
    successful_crosses_percentile: Optional[float] = None
    successful_dribbles_percentile: Optional[float] = None
    duels_won_percentile: Optional[float] = None
    aerial_duels_won_percentile: Optional[float] = None
    touches_percentile: Optional[float] = None
    opposition_box_touches_percentile: Optional[float] = None
    dispossessed_percentile: Optional[float] = None
    fouls_won_percentile: Optional[float] = None
    defcon_percentile: Optional[float] = None
    tackles_percentile: Optional[float] = None
    interceptions_percentile: Optional[float] = None
    blocks_percentile: Optional[float] = None
    fouls_committed_percentile: Optional[float] = None
    recoveries_percentile: Optional[float] = None
    possession_won_final_third_percentile: Optional[float] = None
    dribbled_past_percentile: Optional[float] = None
    clearances_percentile: Optional[float] = None
    goals_percentile: Optional[float] = None
    xg_percentile: Optional[float] = None
    xgot_percentile: Optional[float] = None
    penalty_goals_percentile: Optional[float] = None
    penalties_won_percentile: Optional[float] = None
    assists_percentile: Optional[float] = None
    line_breaking_passes_percentile: Optional[float] = None
    clean_sheets_percentile: Optional[float] = None
    goals_conceded_on_pitch_percentile: Optional[float] = None
    xg_against_on_pitch_percentile: Optional[float] = None
    yellow_cards_percentile: Optional[float] = None
    red_cards_percentile: Optional[float] = None
    penalties_conceded_percentile: Optional[float] = None
    umap_x: Optional[float] = None
    umap_y: Optional[float] = None

class PlayerDetail(PlayerSummary):
    date_of_birth: Optional[str] = None
    preferred_foot: Optional[str] = None
    height_cm: Optional[int] = None
    matches: Optional[int] = None
    starts: Optional[int] = None
    rating: Optional[float] = None
    contract_end: Optional[str] = None
    joined: Optional[str] = None
    last_contract_extension: Optional[str] = None
    market_value_date: Optional[str] = None

class SimilarPlayer(BaseModel):
    player: PlayerSummary
    similarity_score: float
