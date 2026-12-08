import pandas as pd
from ScraperFC import Sofascore
import os
from thefuzz import fuzz, process

def get_player_stats_dataset(year="24/25", league="England Premier League"):
    scraper = Sofascore()
    
    print(f"Scraping total seasonal metrics for {league}...")
    df = scraper.scrape_player_league_stats(
        year=year, 
        league=league, 
        accumulation="total"
    )

    cols_to_numeric = [
        'expectedGoals', 'expectedAssists', 'shotsOnTarget', 
        'accurateFinalThirdPasses', 'successfulDribbles', 'accuratePassesPercentage',
        'tackles', 'interceptions', 'aerialDuelsWonPercentage', 
        'ballRecovery', 'fouls', 'penaltiesTaken', 'minutesPlayed'
    ]
    
    for col in cols_to_numeric:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)

    df = df[df['minutesPlayed'] >= 450].copy()
    print(f"-> Filtered down to {len(df)} players with >= 450 total minutes.")


    df['scaling_factor'] = df['minutesPlayed'] / 90.0
    
    # Avoid dividing by zero if any remaining player has 0 minutes
    df['scaling_factor'] = df['scaling_factor'].replace(0, 1.0)

    df['npxG_total'] = df['expectedGoals'] - (df['penaltiesTaken'] * 0.78) # Assuming an average penalty conversion rate of 78%
    df['npxG_total'] = df['npxG_total'].clip(lower=0)
    
    df['npxg_per90'] = df['npxG_total'] / df['scaling_factor']
    df['xa_per90'] = df['expectedAssists'] / df['scaling_factor']
    df['shots_on_target_per90'] = df['shotsOnTarget'] / df['scaling_factor']
    df['progressive_passes_per90'] = df['accurateFinalThirdPasses'] / df['scaling_factor']
    df['successful_dribbles_per90'] = df['successfulDribbles'] / df['scaling_factor']
    df['tackles_interceptions_per90'] = (df['tackles'] + df['interceptions']) / df['scaling_factor']
    df['ball_recoveries_per90'] = df['ballRecovery'] / df['scaling_factor']
    df['fouls_committed_per90'] = df['fouls'] / df['scaling_factor']
    
    df['pass_completion_percentage'] = df['accuratePassesPercentage']
    df['aerial_duels_won_percentage'] = df['aerialDuelsWonPercentage']

    feature_mapping = {
        'player': 'player_name',
        'team': 'club',
        'minutesPlayed': 'minutes_played',
        'npxg_per90': 'npxg_per90',
        'xa_per90': 'xa_per90',
        'shots_on_target_per90': 'shots_on_target_per90',
        'progressive_passes_per90': 'progressive_passes_per90', 
        'successful_dribbles_per90': 'successful_dribbles_per90',
        'pass_completion_percentage': 'pass_completion_percentage',
        'tackles_interceptions_per90': 'tackles_interceptions_per90',
        'aerial_duels_won_percentage': 'aerial_duels_won_percentage',
        'ball_recoveries_per90': 'ball_recoveries_per90',
        'fouls_committed_per90': 'fouls_committed_per90'
    }
    
    available_keys = [k for k in feature_mapping.keys() if k in df.columns]
    final_df = df[available_keys].rename(columns=feature_mapping)
    final_df = final_df.dropna(subset=['player_name'])
    return final_df

def get_club_dataset(league="England Premier League", year="24/25"):
    scraper = Sofascore()
    club_records = []

    print(f"\nExtracting structural image URLs for: {league}...")
    try:
        df = scraper.scrape_team_league_stats(year=year, league=league)
        cols = df.columns.tolist()
        
        team_id_col = next((c for c in cols if 'team' in c.lower() and 'id' in c.lower()), None)
        team_name_col = next((c for c in cols if 'team' in c.lower() and 'name' in c.lower() or c.lower() == 'team'), None)
        
        if team_name_col:
            sub_df = df[[team_name_col] + ([team_id_col] if team_id_col else [])].drop_duplicates()
            for _, row in sub_df.iterrows():
                club_name = row[team_name_col]
                t_id = row[team_id_col] if team_id_col and pd.notna(row[team_id_col]) else None
                
                club_records.append({
                    "League": league,
                    "Club Name": club_name,
                    "Club Image URL": f"https://api.sofascore.app/api/v1/team/{int(t_id)}/image" if t_id else "Unknown"
                })
                
    except Exception as e:
        print(f"Error extracting data for {league}: {e}")

    os.makedirs("data/raw", exist_ok=True)
    return club_records

def get_all_leagues(leagues=["England Premier League"], years=["24/25"]):
    all_players_df = pd.DataFrame()
    all_clubs = []
    for league in leagues:
        for year in years:
            try:
                league_df = get_player_stats_dataset(year=year, league=league)
                all_players_df = pd.concat([all_players_df, league_df], ignore_index=True)
                all_clubs.extend(get_club_dataset(league=league, year=year))
            except Exception as e:
                print(f"Error processing {league} for year {year}: {e}")

    print(f"\nData processing complete. Final dataset contains {len(all_players_df)} rows.")
    
    os.makedirs("data/raw", exist_ok=True)
    pd.DataFrame(all_clubs).to_csv("data/raw/club_data.csv", index=False, encoding='utf-8')
    print("Saved club data to data/raw/club_data.csv")
    all_players_df.to_csv("data/raw/player_stats.csv", index=False, encoding='utf-8')
    print("Saved clean raw data to data/raw/player_stats.csv")

TRANSFERMARKT_DIR = "data/raw/transfermarkt"


def get_transfermarkt_dataset(transfermarkt_dir=TRANSFERMARKT_DIR):
    """Load the Transfermarkt player profiles from the local export in data/raw/transfermarkt/."""
    players_path = os.path.join(transfermarkt_dir, "players.csv")
    if not os.path.exists(players_path):
        raise FileNotFoundError(f"Transfermarkt players file not found at {players_path}.")

    df = pd.read_csv(players_path)
    print(f"Loaded {len(df)} Transfermarkt player profiles from {players_path}")
    return df


def merge_sofascore_with_transfermarkt(player_stats_path="data/raw/player_stats.csv", transfermarkt_dir=TRANSFERMARKT_DIR):
    sofascore_path = player_stats_path
    output_path = "data/raw/combined_player_dataset.csv"

    if not os.path.exists(sofascore_path):
        print(f"Error: Sofascore stats not found at {sofascore_path}")
        return

    print("Loading datasets...")
    df_sofa = pd.read_csv(sofascore_path)
    df_tm = get_transfermarkt_dataset(transfermarkt_dir)

    tm_columns = [
        'name', 'date_of_birth', 'country_of_citizenship', 'position',
        'foot', 'height_cm', 'image_url', 'market_value_in_eur', 'current_club_name'
    ]

    df_tm_filtered = df_tm[tm_columns].dropna(subset=['name']).copy()

    df_tm_filtered['market_value_in_eur'] = df_tm_filtered['market_value_in_eur'].fillna(0).astype(int)
    # When several Transfermarkt players share a name, keep the most valuable one
    df_tm_filtered = df_tm_filtered.sort_values('market_value_in_eur', ascending=False)

    tm_names = df_tm_filtered['name'].drop_duplicates().tolist()

    print("Aligning player profiles using fuzzy string matching...")
    matched_rows = []

    total_players = len(df_sofa)

    for idx, sofa_row in df_sofa.iterrows():
        print(f"Processing player {idx + 1}/{total_players}: {sofa_row['player_name']}...", end='\r')
        sofa_name = sofa_row['player_name']

        best_match_name, score = process.extractOne(sofa_name, tm_names, scorer=fuzz.token_sort_ratio)

        combined_record = sofa_row.to_dict()
        if score >= 85:
            candidates = df_tm_filtered[df_tm_filtered['name'] == best_match_name]
            # Prefer the candidate whose current club matches the Sofascore club
            club_scores = candidates['current_club_name'].fillna('').apply(
                lambda c: fuzz.token_set_ratio(c, sofa_row.get('club', ''))
            )
            tm_row = candidates.loc[club_scores.idxmax()]

            combined_record['player_name'] = tm_row['name']
            combined_record['date_of_birth'] = tm_row['date_of_birth']
            combined_record['country_of_citizenship'] = tm_row['country_of_citizenship']
            combined_record['transfermarkt_position'] = tm_row['position'] # Named distinctly to avoid clash with sofa's position
            combined_record['preferred_foot'] = tm_row['foot']
            combined_record['height_in_cm'] = tm_row['height_cm']
            combined_record['player_photo_url'] = tm_row['image_url']
            combined_record['market_value_in_eur'] = tm_row['market_value_in_eur']

            print(f"Matched '{sofa_name}' with '{best_match_name}' (Score: {score})")
        else:
            combined_record['player_name'] = None
            combined_record['date_of_birth'] = None
            combined_record['country_of_citizenship'] = None
            combined_record['transfermarkt_position'] = None
            combined_record['preferred_foot'] = None
            combined_record['height_in_cm'] = None
            combined_record['player_photo_url'] = None
            combined_record['market_value_in_eur'] = 0

            print(f"No good match for '{sofa_name}' (Best: '{best_match_name}' with Score: {score})")

        matched_rows.append(combined_record)

    final_df = pd.DataFrame(matched_rows)

    final_df.to_csv(output_path, index=False, encoding='utf-8-sig')
    print(f"\nSuccess! Combined dataset saved to: {output_path}")
    print(f"Total processed players: {len(final_df)}")

if __name__ == "__main__":
    # get_all_leagues(["England Premier League", "Spain La Liga", "Italy Serie A", "France Ligue 1", "Germany Bundesliga"], ["24/25"])
    merge_sofascore_with_transfermarkt()
