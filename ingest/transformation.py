from operator import pos
import os
import ast
import pprint
import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from sklearn.mixture import GaussianMixture
import psycopg2
from psycopg2.extras import execute_values
from umap import UMAP
import csv

PLAYER_ROLES = {
    "ST": "Striker", "forward": "Default Forward",
    "LW": "Winger", "RW": "Winger",
    "LM": "Wide Midfielder", "RM": "Wide Midfielder",
    "AM": "Creative Attacker",
    "CM": "Central Midfielder", "DM": "Central Midfielder", "midfielder": "Default Midfielder",
    "LWB": "Fullback", "RWB": "Fullback", 
    "LB": "Fullback", "RB": "Fullback",
    "CB": "Center Back", "defender": "Default Defender",
    "GK": "Goalkeeper"
}

def safe_read_csv(file_path, **kwargs):
    try:
        return pd.read_csv(file_path, encoding='utf-8', **kwargs)
    except UnicodeDecodeError:
        return pd.read_csv(file_path, encoding='latin1', **kwargs)


DB_CONFIG = {
    "host":     os.getenv("DB_HOST",     "localhost"),
    "port":     int(os.getenv("DB_PORT", "5432")),
    "dbname":   os.getenv("DB_NAME",     "football"),
    "user":     os.getenv("DB_USER",     "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres"),
}

PLAYER_INFO_PATH = "data/raw/fotmob_players_full_info.csv"
PLAYER_STATS_PATH = "data/raw/fotmob_players_all_stats.csv"
PLAYER_CONTRACTS_PATH = "data/raw/players_contracts.csv"
COUNTRIES_PATH = "data/raw/total/countries_data.csv"
LEAGUES_PATH = "data/raw/total/fotmob_leagues.csv"
CLUBS_PATH = "data/raw/total/fotmob_clubs.csv"
PROCESSED_DATA_PATH = "data/processed/combined_player_dataset.csv"

PLAYER_IMAGE_URL = "https://images.fotmob.com/image_resources/playerimages/" # add {player_id}.png to get the image
CLUB_IMAGE_URL = "https://images.fotmob.com/image_resources/logo/teamlogo/" # add {club_id}.png to get the image
LEAGUE_IMAGE_URL = "https://images.fotmob.com/image_resources/logo/leaguelogo/" # add {league_id}.png to get the image

FEATURE_COLS = [
    'npxg_per_90', 'shots_per_90', 'sot_per_90', 
    'headed_shots_per_90', 'xa_per_90', 'succ_pass_per_90', 
    'succ_pass_rate', 'acc_long_balls_per_90', 'succ_long_balls_rate', 
    'chances_created_per_90', 'big_chances_created_per_90', 
    'succ_crosses_per_90', 'succ_crosses_rate', 'succ_dribbles_per_90', 
    'succ_dribbles_rate', 'duels_won_per_90', 'duels_won_rate', 
    'aerials_won_per_90', 'aerials_won_rate', 'touches_per_90', 
    'touches_opp_box_per_90', 'dispossessed_per_90', 'fouls_won_per_90', 
    'defcon_per_90', 'tackles_per_90', 'interceptions_per_90', 
    'blocks_per_90', 'fouls_committed_per_90', 'recoveries_per_90', 
    'poss_won_final_3rd_per_90', 'succ_dribbles_def_per_90', 'clearances_per_90',
    'line_breaking_passes_per_90',

    # 'npxg', 'shots', 'sot', 
    # 'headed_shots', 'xa', 'succ_pass', 
    # 'acc_long_balls',
    # 'chances_created', 'big_chances_created', 
    # 'succ_crosses', 'succ_dribbles', 
    # 'duels_won',
    # 'aerials_won', 'touches', 
    # 'touches_opp_box', 'dispossessed', 'fouls_won', 
    # 'defcon', 'tackles', 'interceptions', 
    # 'blocks', 'fouls_committed', 'recoveries', 
    # 'poss_won_final_3rd', 'succ_dribbles_def', 'clearances'
]

# Stats left out of the similarity vector (still cleaned, ranked and displayed)
SIMILARITY_EXCLUDED = {
    'defcon_per_90',   # sum of tackles, interceptions, blocks and clearances
    'touches_per_90',  # 0.91 correlated with successful passes
}
SIMILARITY_COLS = [c for c in FEATURE_COLS if c not in SIMILARITY_EXCLUDED]

# Shown in the app and ranked, but not used for similarity
DISPLAY_COLS = [
    'goals_per_90', 'xg_per_90', 'xgot_per_90',
    'penalty_goals_per_90', 'penalties_won_per_90', 'assists_per_90',
    'clean_sheets_per_90', 'goals_conceded_on_pitch_per_90', 'xg_against_on_pitch_per_90',
    'yellow_cards_per_90', 'red_cards_per_90', 'penalties_conceded_per_90',
]

# This season's teams and the league each one plays in
TEAM_LEAGUES_PATH = "data/raw/fotmob_team_possession.csv"

# Leagues left out because FotMob does not provide every stat for them. Remove a league from
# this list to bring it back (and drop the missing stat from FEATURE_COLS).
EXCLUDED_LEAGUES = {
    # No npxG, xA or xGOT
    51,    # Finland, Veikkausliiga
    122,   # Czech Republic, 1. Liga
    189,   # Romania, Liga I
    246,   # Ecuador, LigaPro
    252,   # Croatia, HNL
    # No line-breaking passes
    274,   # Colombia, Primera A
    519,   # Egypt, Premier League
    537,   # South Africa, Premier Soccer League
    9080,  # South Korea, K League 1
}

# Only available for the Premier League
PHYSICAL_COLS = ['top_speed', 'distance_covered_per_90', 'running_distance_per_90',
                 'sprint_distance_per_90', 'sprints_per_90']

def merge_player_data():
    if not os.path.exists(PLAYER_INFO_PATH):
        raise FileNotFoundError(f"Player info file not found at {PLAYER_INFO_PATH}. Please run the ingestion script first.")
    if not os.path.exists(PLAYER_STATS_PATH):
        raise FileNotFoundError(f"Player stats file not found at {PLAYER_STATS_PATH}. Please run the ingestion script first.")

    df_info = safe_read_csv(PLAYER_INFO_PATH)
    df_info = df_info.rename(columns={'fotmob_id': 'player_id'})
    df_stats = safe_read_csv(PLAYER_STATS_PATH).drop(columns=PHYSICAL_COLS + ['contract_end'])
    df_contracts = safe_read_csv(PLAYER_CONTRACTS_PATH)

    # Merge dataframes on player_id
    df_merged = pd.merge(df_info, df_stats, on='player_id', how='inner', suffixes=('_info', ''))
    df_merged = pd.merge(df_merged, df_contracts, on='player_id', how='left')

    # The stats page has the latest team; it is empty or 0 for players without a club
    page_team = df_merged['team_id'].where(df_merged['team_id'] > 0)
    df_merged['team_id'] = page_team.fillna(df_merged['team_id_info']).astype(int)
    return df_merged.drop(columns='team_id_info')

def keep_covered_leagues(df):
    """Keep players whose stats come from a collected league that has every stat."""
    collected = set(safe_read_csv(LEAGUES_PATH)['league_id']) - EXCLUDED_LEAGUES
    return df[df['league_id'].isin(collected)]

def load_and_clean_data():
    df = keep_covered_leagues(merge_player_data())
    df = df[df['minutes_played'] >= 900]
    df = df[df['name'].notnull()]
    # df[FEATURE_COLS] = df[FEATURE_COLS].fillna(0)

    invalid_mask = (df[FEATURE_COLS] == 0) | (df[FEATURE_COLS].isna())
    invalid_stats_count = invalid_mask.sum(axis=1)
    df = df[invalid_stats_count < 15].copy()

    df['dob'] = df['dob'].str.slice(0, 10)

    df['primary_position'] = df['positions'].str.split(',').str[0]

    def _roles_for(positions):
        # One role per position, primary first, without duplicates (LW,RW -> Winger once),
        # so a player is ranked once in each distinct role they play.
        if pd.isna(positions):
            return None
        roles = []
        for p in str(positions).split(','):
            p = p.strip()
            if not p:
                continue
            role = PLAYER_ROLES.get(p, p)
            if role not in roles:
                roles.append(role)
        return ','.join(roles) if roles else None

    df['main_role'] = df['positions'].apply(_roles_for)
    df = df[df['main_role'].notna()]

    df = df[df['primary_position'].str.lower() != 'keeper']
    df = df[~df['primary_position'].str.contains('Coach', na=False)]
    df = df[~df['primary_position'].str.contains('defender', na=False)]
    df = df[~df['primary_position'].str.contains('midfielder', na=False)]
    df = df[~df['primary_position'].str.contains('forward', na=False)]
    df = df[~df['primary_position'].str.contains('GK', na=False)]
    
    rate_cols = [c for c in FEATURE_COLS if 'rate' in c]
    volume_cols = [c for c in FEATURE_COLS if 'rate' not in c]

    df[volume_cols] = df[volume_cols].fillna(0)

    # FotMob omits these when the total is 0. A missing xGOT with shots on target is really unknown.
    unknown_xgot = df['xgot_per_90'].isna() & (df['sot_per_90'] > 0)
    df[DISPLAY_COLS] = df[DISPLAY_COLS].fillna(0)
    df.loc[unknown_xgot, 'xgot_per_90'] = np.nan

    for col in rate_cols:
        df[col] = df.groupby(df['main_role'].str.split(',').str[0])[col].transform(lambda x: x.fillna(x.median()))

    # df.to_csv("data/processed/cleaned_player_dataset.csv", index=False, encoding='utf-8')
    return df

def get_percentiles():
    df = load_and_clean_data()

    minutes = df['minutes_played'] / 90
    total = {stat: df[f'{stat}_per_90'] * minutes for stat in TOTAL_STATS}

    # Explode main_role so each player gets one row per role
    roles_series = df['main_role'].str.split(',')
    exploded_idx = []
    exploded_role = []
    for idx, roles in roles_series.items():
        for r in roles:
            if r:
                exploded_idx.append(idx)
                exploded_role.append(r)
    exploded_df = df.loc[exploded_idx].copy()
    exploded_df['_role'] = exploded_role

    # Compute per-90 percentile columns
    per90_stats = PER90_STATS
    inverted_stats = {f'{stat}_per_90' for stat in LOWER_IS_BETTER}

    total_stats = list(total.keys())
    assert total_stats == TOTAL_STATS, "total stats must match TOTAL_STATS (used to map percentiles to DB columns)"
    inverted_total = LOWER_IS_BETTER

    pct_cols = {}
    for stat in per90_stats:
        col_name = f'{stat}_percentile'
        ascending = stat not in inverted_stats
        pct_cols[col_name] = exploded_df[stat].groupby(exploded_df['_role']).rank(pct=True, ascending=ascending) * 100

    for stat in total_stats:
        col_name = f'{stat}_percentile'
        ascending = stat not in inverted_total
        pct_cols[col_name] = total[stat].loc[exploded_df.index].groupby(exploded_df['_role']).rank(pct=True, ascending=ascending) * 100

    exploded_pct = pd.DataFrame(pct_cols, index=exploded_df.index)

    # Collapse back: join percentile values with commas per original index, in role order.
    # A missing value stays as an empty slot ("87.3,,64.1") so position n always belongs to role n.
    def _join_pct(series):
        if series.isna().all():
            return None
        return ','.join('' if pd.isna(x) else f'{x:.1f}' for x in series)

    collapsed_pct = exploded_pct.groupby(exploded_pct.index).agg(_join_pct)

    df = pd.concat([df, pd.DataFrame({**total, **collapsed_pct.to_dict()}, index=df.index)], axis=1)
    return df

def scale_features():
    df = get_percentiles()

    # Scale using Z-score normalization (mean=0, std=1)
    scaler = StandardScaler()
    scaled_features = scaler.fit_transform(df[SIMILARITY_COLS])

    # # ======================================================================================================================================
    # # TODO: Clustering to generate role tags
    # z_cols = [f"{col}_z" for col in FEATURE_COLS]
    # scaled_df = pd.DataFrame(scaled_features, columns=z_cols, index=df.index)
    # df = pd.concat([df, scaled_df], axis=1)

    # striker_df = df[df['main_role'] == 'Striker'].copy()

    # striker_highlight_cols = [
    #     'shots_per_90_z', 
    #     'touches_opp_box_per_90_z', 
    #     # 'touches_per_90_z',
    #     'xa_per_90_z',
    #     'headed_shots_per_90_z',
    #     'poss_won_final_3rd_per_90_z', 
    #     'succ_dribbles_per_90_z',     
    #     'recoveries_per_90_z',
    #     'succ_crosses_per_90_z', 
    #     'acc_long_balls_per_90_z',
    #     # 'aerials_won_per_90_z',         
    # ]

    # X = striker_df[striker_highlight_cols]

    # gmm = GaussianMixture(n_components=4, covariance_type='full', random_state=42, n_init=10)
    # striker_df['cluster_id'] = gmm.fit_predict(X)

    # probabilities = gmm.predict_proba(X)

    # gmm_centroids = pd.DataFrame(gmm.means_, columns=striker_highlight_cols)
    # gmm_centroids.to_csv("data/processed/striker_gmm_centroids.csv", index=False, encoding='utf-8')
    # return
    # KMEANS
    # kmeans = KMeans(n_clusters=4, random_state=42, n_init=10)
    # striker_df['cluster_id'] = kmeans.fit_predict(X)

    # # 1. Advanced Forward
    # # 2. Target Man
    # # 3. False 9
    # centroids = pd.DataFrame(kmeans.cluster_centers_, columns=striker_highlight_cols)
    # centroids.to_csv("data/processed/striker_centroids.csv", index=False, encoding='utf-8')

    # creative_df = df[df['main_role'] == 'Creative Attacker'].copy()
    # X = creative_df[['sot_per_90_z', 'xa_per_90_z', 'succ_crosses_per_90_z', 'succ_dribbles_per_90_z', 'tackles_per_90_z']]

    # return
    # ======================================================================================================================================

    # PCA for dimensionality reduction to 17 dimensions (to remove overlap and redundancy in features)
    pca = PCA(n_components=17)
    pca_stats = pca.fit_transform(scaled_features)

    # UMAP for further dimensionality reduction to 2D for visualization and similarity search
    reducer = UMAP(n_neighbors=15, min_dist=0.1, n_components=2, random_state=42, n_jobs=1, compatibility_layout=True)
    umap_embedding = reducer.fit_transform(pca_stats)

    df = pd.concat([df, pd.DataFrame({
        'stats_vector': [str(list(vector.tolist())) for vector in pca_stats],
        'umap_x': umap_embedding[:, 0],
        'umap_y': umap_embedding[:, 1],
    }, index=df.index)], axis=1)

    


    os.makedirs(os.path.dirname("data/processed/processed_player_dataset.csv"), exist_ok=True)
    df.to_csv("data/processed/processed_player_dataset.csv", index=False, encoding='utf-8')
    print(f"Processed data saved to {"data/processed/processed_player_dataset.csv"}")
    return df

def _connect_db():
    return psycopg2.connect(**DB_CONFIG)

def _float(row, col:str):
    value = row[col]
    if value is None:
        return None
    if isinstance(value, float) and np.isnan(value):
        return None
    if isinstance(value, str) and ',' in value:
        value = value.split(',')[0]
    return float(value)

def insert_countries(cur) -> dict[str, int]:
    if not os.path.exists(COUNTRIES_PATH):
        raise FileNotFoundError(f"Countries data file not found at {COUNTRIES_PATH}. Please ensure it exists.")
    
    df = safe_read_csv(COUNTRIES_PATH).fillna('')
    rows = [(df['country'], df['flag']) for _, df in df.iterrows()]

    execute_values(
        cur,
        """
            INSERT INTO countries (name, flag_url) 
            VALUES %s
            ON CONFLICT DO NOTHING
        """,
        rows
    )

    cur.execute("SELECT id, name FROM countries")
    return {name: id for id, name in cur.fetchall()}


def insert_leagues(cur, country_id_map: dict[str, int]) -> dict[int, int]:
    if not os.path.exists(LEAGUES_PATH):
        raise FileNotFoundError(f"Leagues data file not found at {LEAGUES_PATH}. Please ensure it exists.")
    
    df = safe_read_csv(LEAGUES_PATH).fillna('')
    rows =  [(row['league'], country_id_map.get(row['country'], None), LEAGUE_IMAGE_URL + f"{row['league_id']}.png") for _, row in df.iterrows()]
    fotmob_map = {row['league_id']: row['league'] for _, row in df.iterrows()}
    execute_values(
        cur,
        """
            INSERT INTO leagues (name, country_id, logo_url) 
            VALUES %s
            ON CONFLICT DO NOTHING
        """,
        rows
    )
    cur.execute("SELECT id, name FROM leagues")
    db_map = {name: id for id, name in cur.fetchall()}
    out_map = {k: db_map[v] for k, v in fotmob_map.items() if v in db_map} #fotmob_id -> db_id
    return out_map


def insert_clubs(cur, league_id_map: dict[int, int]) -> dict[int, int]:
    if not os.path.exists(CLUBS_PATH):
        raise FileNotFoundError(f"Clubs data file not found at {CLUBS_PATH}. Please ensure it exists.")
        
    # The clubs file is from last season: this season's teams add promoted clubs and correct the leagues
    cols = ['league_id', 'team_id', 'team_name']
    df = pd.concat([safe_read_csv(TEAM_LEAGUES_PATH)[cols], safe_read_csv(CLUBS_PATH)[cols]])
    df = df.dropna(subset=['team_id', 'team_name']).drop_duplicates('team_id')
    df['team_id'] = df['team_id'].astype(int)
    rows = [(row['team_name'], league_id_map.get(row['league_id'], None), CLUB_IMAGE_URL + f"{row['team_id']}.png") for _, row in df.iterrows()]
    inserted_rows = execute_values(
        cur,
        """
            INSERT INTO clubs (name, league_id, logo_url) 
            VALUES %s
            RETURNING id
        """,
        rows,
        fetch=True
    )
    out_map = {team_id: db_id for team_id, (db_id,) in zip(df['team_id'], inserted_rows)} # fotmob_id -> db_id
    return out_map


# ---------------------------------------------------------------------------------------------
# Column names: the dataframe uses short names (sot_per_90, succ_pass_per_90 ...), the database
# uses long names (shots_on_target_per90, successful_passes_per90 ...). The lists below are kept
# in the same order so they can be zipped into an explicit dataframe -> database mapping.
# ---------------------------------------------------------------------------------------------
PER90_STATS = [
    'npxg_per_90', 'shots_per_90', 'sot_per_90', 'headed_shots_per_90',
    'xa_per_90', 'succ_pass_per_90', 'succ_pass_rate',
    'acc_long_balls_per_90', 'succ_long_balls_rate',
    'chances_created_per_90', 'big_chances_created_per_90',
    'succ_crosses_per_90', 'succ_crosses_rate', 'succ_dribbles_per_90',
    'succ_dribbles_rate', 'duels_won_per_90', 'duels_won_rate',
    'aerials_won_per_90', 'aerials_won_rate', 'touches_per_90',
    'touches_opp_box_per_90', 'dispossessed_per_90', 'fouls_won_per_90',
    'defcon_per_90', 'tackles_per_90', 'interceptions_per_90',
    'blocks_per_90', 'fouls_committed_per_90', 'recoveries_per_90',
    'poss_won_final_3rd_per_90', 'succ_dribbles_def_per_90', 'clearances_per_90',
    'goals_per_90', 'xg_per_90', 'xgot_per_90',
    'penalty_goals_per_90', 'penalties_won_per_90', 'assists_per_90',
    'line_breaking_passes_per_90', 'clean_sheets_per_90', 'goals_conceded_on_pitch_per_90',
    'xg_against_on_pitch_per_90', 'yellow_cards_per_90', 'red_cards_per_90',
    'penalties_conceded_per_90',
]
TOTAL_STATS = [
    'npxg', 'shots', 'sot', 'headed_shots', 'xa', 'succ_pass', 'acc_long_balls',
    'chances_created', 'big_chances_created', 'succ_crosses', 'succ_dribbles',
    'duels_won', 'aerials_won', 'touches', 'touches_opp_box', 'dispossessed',
    'fouls_won', 'defcon', 'tackles', 'interceptions', 'blocks', 'fouls_committed',
    'recoveries', 'poss_won_final_3rd', 'succ_dribbles_def', 'clearances',
    'goals', 'xg', 'xgot',
    'penalty_goals', 'penalties_won', 'assists',
    'line_breaking_passes', 'clean_sheets', 'goals_conceded_on_pitch',
    'xg_against_on_pitch', 'yellow_cards', 'red_cards',
    'penalties_conceded',
]
LOWER_IS_BETTER = {
    'dispossessed', 'fouls_committed', 'succ_dribbles_def', 'goals_conceded_on_pitch',
    'xg_against_on_pitch', 'yellow_cards', 'red_cards', 'penalties_conceded',
}
PCT_PER90_COLS = [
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
    'goals_per_90_percentile', 'xg_per_90_percentile',
    'xgot_per_90_percentile', 'penalty_goals_per_90_percentile',
    'penalties_won_per_90_percentile', 'assists_per_90_percentile',
    'line_breaking_passes_per_90_percentile', 'clean_sheets_per_90_percentile',
    'goals_conceded_on_pitch_per_90_percentile', 'xg_against_on_pitch_per_90_percentile',
    'yellow_cards_per_90_percentile', 'red_cards_per_90_percentile',
    'penalties_conceded_per_90_percentile',
]
PCT_TOTAL_COLS = [
    'npxg_percentile', 'shots_percentile', 'shots_on_target_percentile',
    'headed_shots_percentile', 'xa_percentile',
    'successful_passes_percentile', 'accurate_long_balls_percentile',
    'chances_created_percentile', 'big_chances_created_percentile',
    'successful_crosses_percentile', 'successful_dribbles_percentile',
    'duels_won_percentile', 'aerial_duels_won_percentile',
    'touches_percentile', 'opposition_box_touches_percentile',
    'dispossessed_percentile', 'fouls_won_percentile',
    'defcon_percentile', 'tackles_percentile',
    'interceptions_percentile', 'blocks_percentile',
    'fouls_committed_percentile', 'recoveries_percentile',
    'possession_won_final_third_percentile', 'dribbled_past_percentile',
    'clearances_percentile',
    'goals_percentile', 'xg_percentile', 'xgot_percentile',
    'penalty_goals_percentile', 'penalties_won_percentile', 'assists_percentile',
    'line_breaking_passes_percentile', 'clean_sheets_percentile', 'goals_conceded_on_pitch_percentile',
    'xg_against_on_pitch_percentile', 'yellow_cards_percentile', 'red_cards_percentile',
    'penalties_conceded_percentile',
]
ALL_PCT_COLS = PCT_PER90_COLS + PCT_TOTAL_COLS
assert len(PER90_STATS) == len(PCT_PER90_COLS) and len(TOTAL_STATS) == len(PCT_TOTAL_COLS)
# database percentile column -> dataframe column produced by get_percentiles()
PCT_DB_TO_DF = {
    **{db: f'{s}_percentile' for db, s in zip(PCT_PER90_COLS, PER90_STATS)},
    **{db: f'{s}_percentile' for db, s in zip(PCT_TOTAL_COLS, TOTAL_STATS)},
}


def insert_players(cur, df: pd.DataFrame, club_id_map: dict[str, int], country_id_map: dict[str, int]) -> dict[int, int]:
    RAW_STATS = ['minutes_played'] + PER90_STATS
    RAW_DB_NAMES = [
        'minutes_played',
        'npxg_per90', 'shots_per90', 'shots_on_target_per90', 'headed_shots_per90',
        'xa_per90', 'successful_passes_per90', 'successful_pass_rate',
        'accurate_long_balls_per90', 'accurate_long_balls_rate',
        'chances_created_per90', 'big_chances_created_per90',
        'successful_crosses_per90', 'successful_cross_rate', 'successful_dribbles_per90',
        'successful_dribble_rate', 'duels_won_per90', 'duel_success_rate',
        'aerial_duels_won_per90', 'aerial_duel_success_rate', 'touches_per90',
        'opposition_box_touches_per90', 'dispossessed_per90', 'fouls_won_per90',
        'defcon_per90', 'tackles_per90', 'interceptions_per90',
        'blocks_per90', 'fouls_committed_per90', 'recoveries_per90',
        'possession_won_final_third_per90', 'dribbled_past_per90', 'clearances_per90',
        'goals_per90', 'xg_per90', 'xgot_per90',
        'penalty_goals_per90', 'penalties_won_per90', 'assists_per90',
        'line_breaking_passes_per90', 'clean_sheets_per90', 'goals_conceded_on_pitch_per90',
        'xg_against_on_pitch_per90', 'yellow_cards_per90', 'red_cards_per90',
        'penalties_conceded_per90',
    ]
    assert len(RAW_STATS) == len(RAW_DB_NAMES)
    PROFILE_COLS = ['matches', 'starts', 'rating', 'contract_end', 'joined', 'last_contract_extension', 'market_value_date']
    INSERT_COLS = (
        ['name', 'date_of_birth', 'main_position', 'preferred_foot', 'height_cm',
         'club_id', 'country_id', 'photo_url', 'current_market_value_eur', 'alternate_positions']
        + PROFILE_COLS
        + RAW_DB_NAMES
        + ALL_PCT_COLS
        + ['umap_x', 'umap_y', 'stats_vector']
    )

    def _first_pct(row, col):
        val = row.get(col)
        if val is None or (isinstance(val, float) and np.isnan(val)):
            return None
        if isinstance(val, str) and ',' in val:
            val = val.split(',')[0].strip()
        return float(val) if val else None

    def _vec_string(row):
        vec = row.get('stats_vector')
        if vec is None or vec == 'None':
            return None
        if isinstance(vec, str):
            vec = ast.literal_eval(vec)
        return '[' + ','.join(f"{v:.8f}" for v in vec) + ']'

    rows = []
    fotmob_player_ids = []
    df = df.drop_duplicates(subset=['player_id'], keep='first').copy()
    df['dob'] = df['dob'].astype(str).str.strip()
    df['dob'] = pd.to_datetime(df['dob'], dayfirst=True, format='mixed', errors='coerce').dt.date
    for _, row in df.iterrows():
        fotmob_player_id = int(row['player_id']) if pd.notna(row['player_id']) else None
        if fotmob_player_id is None:
            continue

        country_id = country_id_map.get(row['country'], None)
        club_id = club_id_map.get(row['team_id'], None)
        name = row['name'] if pd.notna(row['name']) else None
        dob = row['dob'] if pd.notna(row['dob']) else None
        value = int(row['transfermarkt_value']) if pd.notna(row['transfermarkt_value']) else 0
        height = int(row['height_cm']) if pd.notna(row['height_cm']) else None
        main_position = row['positions'].split(',')[0].strip() if pd.notna(row['positions']) else None
        all_positions = [p.strip() for p in row['positions'].split(',')] if pd.notna(row['positions']) else []
        alt_positions = [p for p in all_positions[1:] if p] if len(all_positions) > 1 else []
        foot = row['preferred_foot'] if pd.notna(row['preferred_foot']) else None
        photo_url = PLAYER_IMAGE_URL + f"{fotmob_player_id}.png"

        r = row.to_dict()
        vals = [name, dob, main_position, foot, height, club_id, country_id, photo_url, value, alt_positions or None]
        vals += [None if pd.isna(r[c]) else r[c] for c in PROFILE_COLS]
        for s in RAW_STATS:
            v = r.get(s)
            vals.append(None if v is None or (isinstance(v, float) and np.isnan(v)) else float(v))
        for c in ALL_PCT_COLS:
            vals.append(_first_pct(r, PCT_DB_TO_DF[c]))
        vals.append(r.get('umap_x'))
        vals.append(r.get('umap_y'))
        vals.append(_vec_string(r))

        rows.append(tuple(vals))
        fotmob_player_ids.append(fotmob_player_id)

    cols_sql = ', '.join(f'"{c}"' for c in INSERT_COLS)
    inserted_rows = execute_values(
        cur,
        f"""
            INSERT INTO players ({cols_sql})
            VALUES %s
            RETURNING id
        """,
        rows,
        fetch=True
    )
    return {fotmob_player_id: db_id for fotmob_player_id, (db_id,) in zip(fotmob_player_ids, inserted_rows)}


def insert_player_alternate_positions(cur, df: pd.DataFrame, player_id_map: dict[int, int]):
    def _nth_pct(row, col, n):
        val = row.get(col)
        if val is None or (isinstance(val, float) and np.isnan(val)):
            return None
        if isinstance(val, str):
            parts = val.split(',')
            if n < len(parts):
                val = parts[n].strip()
                return float(val) if val else None
        return None

    seen = set()
    rows = []
    for _, row in df.iterrows():
        fotmob_player_id = int(row['player_id']) if pd.notna(row['player_id']) else None
        player_id = player_id_map.get(fotmob_player_id, None)
        if player_id is None:
            continue

        main_role = row.get('main_role')
        if pd.isna(main_role) or not main_role:
            continue
        roles = [r.strip() for r in str(main_role).split(',')]
        if len(roles) <= 1:
            continue
        for i, role in enumerate(roles[1:], start=1):
            key = (player_id, role)
            if key in seen:
                continue
            seen.add(key)
            vals = [player_id, role]
            for c in ALL_PCT_COLS:
                vals.append(_nth_pct(row, PCT_DB_TO_DF[c], i))
            rows.append(tuple(vals))

    if not rows:
        return 0

    cols =['player_id', 'role'] + ALL_PCT_COLS
    cols_sql = ', '.join(f'"{c}"' for c in cols)
    execute_values(
        cur,
        f"""
            INSERT INTO player_alternate_positions ({cols_sql})
            VALUES %s
            ON CONFLICT (player_id, role) DO UPDATE SET
                {', '.join(f'"{c}" = EXCLUDED."{c}"' for c in ALL_PCT_COLS)}
        """,
        rows
    )
    return len(rows)

def run():
    print("=" * 60)
    print("Phase 3 - Transform & Load")
    print("=" * 60)
 
    # --- Transform ---
    print("\n[1/2] Cleaning & vectorising...")
    df = scale_features()
 
    # --- Load ---
    print("\n[2/2] Inserting into PostgreSQL...")
    conn = _connect_db()
    conn.autocommit = False
    cur = conn.cursor()
 
    try: 
        print("  -> countries")
        country_id_map = insert_countries(cur)
        print(f"     {len(country_id_map)} countries")

        print("\n  -> leagues")
        league_id_map = insert_leagues(cur, country_id_map)
        print(f"     {len(league_id_map)} leagues")

        print("  -> clubs")
        club_id_map = insert_clubs(cur, league_id_map)
        print(f"     {len(club_id_map)} clubs")
 
        print("  -> players")
        player_id_map = insert_players(cur, df, club_id_map, country_id_map)
        print(f"     {len(player_id_map)} players")
 
        print("  -> player_alternate_positions")
        n_alt = insert_player_alternate_positions(cur, df, player_id_map)
        print(f"     {n_alt} alternate roles")
 
        conn.commit()
        print("\nOK: All data committed successfully.")
 
    except Exception as exc:
        conn.rollback()
        print(f"\nError - transaction rolled back.\n  {exc}")
        raise
 
    finally:
        cur.close()
        conn.close()
 
 
if __name__ == "__main__":
    run()
 