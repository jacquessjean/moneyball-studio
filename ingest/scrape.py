import requests
from bs4 import BeautifulSoup
import json
import pandas as pd
from pprint import pprint
import os
import csv
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from itertools import combinations, permutations
import kagglehub
from kagglehub import KaggleDatasetAdapter
from thefuzz import fuzz, process
from unidecode import unidecode

POSITION_MAP = {
    "Keeper": "GK",
    "Left Back": "LB",
    "Right Back": "RB",
    "Left Wing-Back": "LWB",
    "Right Wing-Back": "RWB",
    "Center Back": "CB",
    "Defensive Midfielder": "DM",
    "Central Midfielder": "CM",
    "Left Midfielder": "LM",
    "Right Midfielder": "RM",
    "Attacking Midfielder": "AM",
    "Left Winger": "LW",
    "Right Winger": "RW",
    "Striker": "ST",
}

with open(os.path.join('data', 'raw', 'total', 'fotmob_leagues.csv'), 'r') as f:
    reader = csv.reader(f)
    next(reader)
    LEAGUES = {int(rows[0]): (rows[1], rows[2]) for rows in reader} # league_id: (country_name, league_name)

def get_league_season_id(league_id: int = 47) -> tuple:
    """
        Get the season IDs for the 2025/2026, 2024/2025, and 2023/2024 seasons for a given Fotmob league
        Input:
            league_id: Fotmob league ID (int)
        Output:
            one: 2025/2026 season ID (int)
            two: 2024/2025 season ID (int)
            three: 2023/2024 season ID (int)
            is_two_year_season: True if the league has a two-year season format, False otherwise
    """
    url = f"https://www.fotmob.com/api/data/leagues?id={league_id}&ccode3=EGY"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    print(f"Connecting to user-facing endpoint: {url}")
    response = requests.get(url, headers=headers)
    if response.status_code != 200:
        print(f"HTTP Connection failed: {response.status_code}")
        return (None, None, None, None)
    one = two = three = None
    json = response.json()
    is_two_year_season = json['allAvailableSeasons'][0].split('/')[0] != json['allAvailableSeasons'][0]
    try:
        seasons = json['stats']['seasonStatLinks']
    except KeyError:
        print("Error: 'seasonStatLinks' not found in JSON response")
        return (None, None, None, None)
    if is_two_year_season:
        for season in seasons:
            if season['Name'] == "2025/2026":
                one = season['TournamentId']
            elif season['Name'] == "2024/2025":
                two = season['TournamentId']
            elif season['Name'] == "2023/2024":
                three = season['TournamentId']
                return one, two, three, is_two_year_season
    else:
        for season in seasons:
            if season['Name'] == "2026":
                one = season['TournamentId']
            if season['Name'] == "2025":
                two = season['TournamentId']
            if season['Name'] == "2024":
                three = season['TournamentId']
                return one, two, three, is_two_year_season
    return one, two, three, is_two_year_season

    
def get_all_league_season_ids():
    """
        Get the season IDs for all leagues in the LEAGUES dictionary
        Output:
            df_one: DataFrame containing season IDs for leagues with one-year seasons
            df_two: DataFrame containing season IDs for leagues with two-year seasons
    """

    one_year_seasons = []
    two_year_seasons = []
    for league_id, (league_name, country_name) in LEAGUES.items():
        one, two, three, is_two_year_season = get_league_season_id(league_id=league_id)
        if is_two_year_season:
            two_year_seasons.append((league_id, league_name, country_name, one, two, three))
        else:
            one_year_seasons.append((league_id, league_name, country_name, one, two, three))
    df_one = pd.DataFrame(one_year_seasons, columns=['league_id', 'league_name', 'country_name', '2025-2026_season_id', '2024-2025_season_id', '2023-2024_season_id'])
    df_two = pd.DataFrame(two_year_seasons, columns=['league_id', 'league_name', 'country_name', '2025-2026_season_id', '2024-2025_season_id', '2023-2024_season_id'])

    df_one.to_csv(os.path.join('data', 'raw', f'fotmob_league_season_ids_one_year.csv'), index=False)
    df_two.to_csv(os.path.join('data', 'raw', f'fotmob_league_season_ids_two_year.csv'), index=False)
    return df_one, df_two


def get_club(league_id: int = 47, season: str = "2025/2026"):
    """
    Get the clubs for a given Fotmob league and season
    Inputs:
        league_id: Fotmob league ID (int)
        season: Season format (str)
    Output:
        df: DataFrame containing 'league_id', 'team_id', and 'team_name'
    """

    f, s = season.split('/')
    # url = f"https://www.fotmob.com/api/data/leagues?id={league_id}&ccode3=EGY&season={f}%2F{s}"
    url = f"https://www.fotmob.com/api/data/leagues?id=230&ccode3=EGY&season=2025%2F2026"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    list = []

    print(f"Connecting to user-facing endpoint: {url}")
    response = requests.get(url, headers=headers)

    if response.status_code != 200:
        print(f"HTTP Connection failed: {response.status_code}")
        return None

    data = response.json()
    tables_list = []
    if data['table'] is None:
        response = requests.get(url, headers=headers)
        data = response.json()
        print("NONE")
    try:
        tables_list.append(data['table'][0]['data']['table']['all']) 
    except KeyError:
        tables = data['table'][0]['data']['tables']
        for i in range(len(tables)):
            tables_list.append(tables[i]['table']['all'])

    for table in tables_list:
        for team in table:
            team_id = team['id']
            team_name = team['name']
            list.append((league_id, team_id, team_name))

    df = pd.DataFrame(list, columns=['league_id', 'team_id', 'team_name'])
    return df


def get_all_clubs():
    """
    Get all clubs for all leagues in the LEAGUES dictionary
    """
    print(LEAGUES)
    df = pd.DataFrame()
    for league_id, (league_name, country_name) in LEAGUES.items():
        new_df = get_club(league_id=league_id, season="2025/2026")
        if new_df is not None:
            df = pd.concat([df, new_df], ignore_index=True)
    df.to_csv(os.path.join('data', 'raw', f'fotmob_clubs.csv'), index=False)
    print(f"Data saved to data/raw/fotmob_clubs.csv")
    return df


def get_player_ids(league_id: int = 47, season_id: int = 27110, is_two_year_season: bool = True):
    """
        Get the player IDs for a given Fotmob league and season
        Inputs:
            league_id: Fotmob league ID (int)
            season_id: Fotmob season ID (int)
            is_two_year_season: True if the league has a two-year season format, False otherwise
        Output:
            df: DataFrame containing 'player_id', 'name', and 'season_type'
    """

    url = f"https://www.fotmob.com/api/data/leagueseasondeepstats?id={league_id}&season={season_id}&type=players&stat=mins_played"
    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br",
        "accept-language": "en-US,en;q=0.9",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    print(f"Connecting to user-facing endpoint: {url}")
    response = requests.get(url, headers=headers)
    
    if response.status_code != 200:
        print(f"HTTP Connection failed: {response.status_code}")
        return None
            
    data = response.json()
    stats_list = data['statsData']
    season_type = 2 if is_two_year_season else 1
    player_data = [(player['id'], player['teamId'], player['name'], season_type) for player in stats_list]

    df = pd.DataFrame(player_data, columns=['player_id', 'team_id', 'name', 'season_type'])

    if df.empty:
        url_apertura = f"https://www.fotmob.com/api/data/leagueseasondeepstats?id={league_id}&season={season_id}-Apertura&type=players&stat=mins_played"
        print(f"Connecting to user-facing endpoint: {url_apertura}")
        response = requests.get(url_apertura, headers=headers)
        if response.status_code != 200:
            print(f"HTTP Connection failed: {response.status_code}")
            return None
            
        data = response.json()
        stats_list = data['statsData']
        season_type = 2 if is_two_year_season else 1
        player_data_apertura = [(player['id'], player['teamId'], player['name'], season_type) for player in stats_list]

        df_apertura = pd.DataFrame(player_data_apertura, columns=['player_id', 'team_id', 'name', 'season_type'])
        return df_apertura

    # url_clausura = f"https://www.fotmob.com/api/data/leagueseasondeepstats?id={league_id}&season={season_id}-Clausura&type=players&stat=mins_played"
    # print(f"Connecting to user-facing endpoint: {url_clausura}")
    # response = requests.get(url_clausura, headers=headers)
    # if response.status_code != 200:
    #     print(f"HTTP Connection failed: {response.status_code}")
    #     return None

    # data = response.json()
    # stats_list = data['statsData']
    # season_type = 2 if is_two_year_season else 1
    # player_data_clausura = [(player['id'], player['teamId'], player['name'], season_type) for player in stats_list]
    # df_clausura = pd.DataFrame(player_data_clausura, columns=['player_id', 'team_id', 'name', 'season_type'])

    #     df = pd.concat([df_apertura, df_clausura]).groupby(['player_id', 'team_id', 'name', 'season_type'], as_index=False).sum()
    #     return df
    return df

def get_all_players_ids():
    """
        Get all player IDs for all one and two-year leagues
        Output:
            df: DataFrame containing 'player_id', 'team_id', 'name', and 'season_type'
    """

    df_one = pd.read_csv(os.path.join('data', 'raw', 'fotmob_league_season_ids_one_year_temp.csv'))
    df_two = pd.read_csv(os.path.join('data', 'raw', 'fotmob_league_season_ids_two_year_temp.csv'))
    dictionnary_one = {row['league_id']: row['2025-2026_season_id'] for _, row in df_one.iterrows()}
    dictionnary_two = {row['league_id']: row['2025-2026_season_id'] for _, row in df_two.iterrows()}
    
    df = pd.DataFrame()

    for league_id, season_id in dictionnary_two.items():
        league_name, country_name = LEAGUES[league_id]
        print(f"League: {league_name}, Country: {country_name}, league_id: {league_id}, Season ID: {season_id}")
        if season_id is None:
            continue
        new_df = get_player_ids(league_id=league_id, season_id=season_id, is_two_year_season=True)
        if new_df is not None:
            print(new_df)
            df = pd.concat([df, new_df], ignore_index=False)
        else:
            return None

    for league_id, season_id in dictionnary_one.items():
        league_name, country_name = LEAGUES[league_id]
        print(f"League: {league_name}, Country: {country_name}, league_id: {league_id}, Season ID: {season_id}")
        if season_id is None:
            continue
        new_df = get_player_ids(league_id=league_id, season_id=season_id, is_two_year_season=False)
        if new_df is not None:
            print(new_df)
            df = pd.concat([df, new_df], ignore_index=False)
        else:
            return None
    df = df.drop_duplicates(subset=['player_id'], keep='first')
    df.to_csv(os.path.join('data', 'raw', f'fotmob_players_ids.csv'), index=False)
    return df


TRANSFERMARKT_DIR = os.path.join('data', 'raw', 'transfermarkt')


# Leagues and clubs come from the Kaggle Transfermarkt dataset (more complete club coverage);
# players and market values come from the local export in TRANSFERMARKT_DIR.
# Kaggle credentials: set KAGGLE_USERNAME / KAGGLE_KEY env vars or use ~/.kaggle/kaggle.json.
KAGGLE_TRANSFERMARKT_DATASET = "kberkek00/transfermarkt-datas"


def get_transfermarkt_league_ids():
    """
        Load league IDs from the Transfermarkt dataset on Kaggle.
        Output:
            dataframe with columns 'competition_id', 'competition' and 'country'
    """
    print("Loading league_ids from Kaggle dataset...")
    df = kagglehub.dataset_load(
        KaggleDatasetAdapter.PANDAS,
        KAGGLE_TRANSFERMARKT_DATASET,
        "TransferMarkt/competition_list.csv"
    )
    return df[['competition_id', 'competition', 'country']]

def get_transfermarkt_club_ids():
    """
        Load club IDs from the Transfermarkt dataset on Kaggle.
        Output:
            dataframe with columns 'competition_id', 'team_id' and 'team'
    """
    print("Loading club_ids from Kaggle dataset...")
    df = kagglehub.dataset_load(
        KaggleDatasetAdapter.PANDAS,
        KAGGLE_TRANSFERMARKT_DATASET,
        "TransferMarkt/team.csv"
    )
    return df[['competition_id', 'team_id', 'team']]

def get_transfermarkt_player_ids():
    """
        Load player IDs from the local Transfermarkt export (data/raw/transfermarkt/players.csv).
        Output:
            dataframe with columns 'team_id', 'tmid' and 'player'
    """
    print("Loading player_ids from local Transfermarkt export...")
    df = pd.read_csv(os.path.join(TRANSFERMARKT_DIR, 'players.csv'))
    df = df.rename(columns={'current_club_id': 'team_id', 'player_id': 'tmid', 'name': 'player'})
    return df[['team_id', 'tmid', 'player']]

def merge_leagues():
    """
        Merge Transfermarkt league IDs with Fotmob league IDs using fuzzy string matching.
        Inputs: 
            Transfermarkt league IDs
            Fotmob league IDs
        Output:
            Dictionary mapping Transfermarkt competition_id to Fotmob league_id
    """
    df_tm_leagues = get_transfermarkt_league_ids()
    tm_leagues = df_tm_leagues['competition'].tolist()
    tm_leagues_cleaned = {unidecode(name): name for name in tm_leagues}
    tm_leagues_dict = {row['competition_id']: row['competition'] for _, row in df_tm_leagues.iterrows()}

    df_fotmob_leagues = pd.read_csv(os.path.join('data', 'raw', 'total', 'fotmob_leagues.csv'))
    df_mapping = pd.DataFrame(columns=['tm_competition_id', 'fotmob_league_id', 'score'])

    count = 0
    for idx, row in df_fotmob_leagues.iterrows():
        print(f"Processing league {count}/{len(df_fotmob_leagues)}: {row['league']}...", end='\r')
        count += 1

        fotmob_country = row['country']
        fotmob_league_name = row['league']
        fotmob_league_name_cleaned = unidecode(fotmob_league_name)

        tm_leagues = df_tm_leagues.loc[df_tm_leagues['country'] == fotmob_country, 'competition_id'].tolist()
        tm_dict = {row['competition_id']: row['competition'] for _, row in df_tm_leagues.iterrows() if row['competition_id'] in tm_leagues}
        # for ids in tm_leagues:
        #     print(f"Transfermarkt league ID: {ids}, League Name: {tm_leagues_dict[ids]}")
        tm_leagues_cleaned = {unidecode(tm_leagues_dict[ids]): tm_leagues_dict[ids] for ids in tm_leagues}
        # pprint(tm_leagues_cleaned)

        if not tm_leagues_cleaned:
            print(f"No Transfermarkt leagues found for country: {fotmob_country}")
            continue

        best_match_name, score = process.extractOne(fotmob_league_name_cleaned, list(tm_leagues_cleaned), scorer=fuzz.token_sort_ratio)
        # if score > 99:
        #     #print(f"Matched '{fotmob_league_name_cleaned}' with '{best_match_name}' (Score: {score})")
        original_name = tm_leagues_cleaned[best_match_name]
        competition_id = None
        for k, v in tm_dict.items():
            if v == original_name:
                competition_id = k
        # competition_id = tm_dict[tm_leagues_cleaned[best_match_name]]
        df_mapping = pd.concat([df_mapping, pd.DataFrame([{
            'tm_competition_id': competition_id,
            'tm_league_name': best_match_name,
            'fotmob_league_id': row['league_id'],
            'fotmob_league_name': fotmob_league_name,
            'score': score
        }])], ignore_index=True)
        # else:
        #     print(f"No good match for '{fotmob_league_name_cleaned}' (Best match: '{best_match_name}', Score: {score})")
    
    df_mapping.to_csv(os.path.join('data', 'raw', 'mapped_leagues.csv'), index=False)

def merge_clubs():
    """
        Merge Transfermarkt club IDs with Fotmob club IDs using fuzzy string matching.
        Inputs: 
            Transfermarkt club IDs
            Fotmob club IDs
        Output:
            Dictionary mapping Transfermarkt team_id to Fotmob Team ID
    """
    league_mapping_df = pd.read_csv(os.path.join('data', 'raw', 'mapped_leagues_temp.csv'))
    league_map = {row['tm_competition_id']: row['fotmob_league_id'] for _, row in league_mapping_df.iterrows()}

    df_tm_clubs = get_transfermarkt_club_ids() # competition_id, team_id, team

    # df_fotmob_clubs = get_all_clubs()
    df_fotmob_clubs = pd.read_csv(os.path.join('data', 'raw', 'total', 'fotmob_clubs.csv'))
    tm_to_fotmob_mapping = pd.DataFrame(columns=['tm_team_id', 'fotmob_team_id', 'tm_name', 'fotmob_name', 'status'])

    for tm_id, fotmob_id in league_map.items(): # iterate over leagues
        print(f"Processing TM League ID: {tm_id} | FotMob League ID: {fotmob_id}")
        df_temp_tm = df_tm_clubs[df_tm_clubs['competition_id'] == tm_id]
        df_temp_fotmob = df_fotmob_clubs[df_fotmob_clubs['league_id'] == fotmob_id]
        print(df_temp_fotmob)
        print(df_temp_tm)
        tm_clubs = df_temp_tm['team'].tolist()
        tm_clubs_cleaned = {unidecode(name): name for name in tm_clubs}
        tm_clubs_dict = {row['team']: row['team_id'] for _, row in df_temp_tm.iterrows()}
        for idx, row in df_temp_fotmob.iterrows(): # iterate over clubs in the league
            fotmob_club_name = row['team_name']
            fotmob_club_name_cleaned = unidecode(fotmob_club_name)
            best_match_name, score = process.extractOne(fotmob_club_name_cleaned, list(tm_clubs_cleaned), scorer=fuzz.token_sort_ratio)
            first_best_match = best_match_name
            if score > 99:
                print(f"Matched '{fotmob_club_name}' with '{best_match_name}' (Score: {score})")
                team_id = tm_clubs_dict[tm_clubs_cleaned[best_match_name]]
                tm_to_fotmob_mapping.loc[len(tm_to_fotmob_mapping)] = [team_id, row['team_id'], tm_clubs_cleaned[best_match_name], fotmob_club_name, 'matched']
                continue

            # Try removing the middle word of the club name and matching again
            temp_fotmob_name = fotmob_club_name_cleaned.split()[0] + ' ' + fotmob_club_name_cleaned.split()[-1] if len(fotmob_club_name_cleaned.split()) > 2 else fotmob_club_name_cleaned
            best_match_name, score = process.extractOne(temp_fotmob_name, list(tm_clubs_cleaned), scorer=fuzz.token_sort_ratio)
            if score > 99:
                print(f"Matched '{fotmob_club_name}' with '{best_match_name}' (Score: {score})")
                print(tm_updated_clubs)
                print(best_match_name)
                index = tm_updated_clubs.index(best_match_name)
                original_name = tm_clubs[index]
                team_id = tm_clubs_dict[original_name]
                tm_to_fotmob_mapping.loc[len(tm_to_fotmob_mapping)] = [team_id, row['team_id'], original_name, fotmob_club_name, 'matched']
                continue            
            
            # Try matching with the first word of the club name
            tm_updated_clubs = [f"{club.split()[0]}" for club in tm_clubs_cleaned]
            best_match_name, score = process.extractOne(fotmob_club_name_cleaned, tm_updated_clubs, scorer=fuzz.token_sort_ratio)
            if score > 99:
                print(f"Matched '{fotmob_club_name}' with '{best_match_name}' (Score: {score})")
                index = tm_updated_clubs.index(best_match_name)
                original_name = tm_clubs[index]
                team_id = tm_clubs_dict[original_name]
                tm_to_fotmob_mapping.loc[len(tm_to_fotmob_mapping)] = [team_id, row['team_id'], original_name, fotmob_club_name, 'matched']
                continue
            
            # Try matching with the second word of the club name
            tm_updated_clubs = [f"{club.split()[1]}" if len(club.split()) > 1 else club for club in tm_clubs_cleaned]
            best_match_name, score = process.extractOne(fotmob_club_name_cleaned, tm_updated_clubs, scorer=fuzz.token_sort_ratio)
            if score > 99:
                print(f"Matched '{fotmob_club_name}' with '{best_match_name}' (Score: {score})")
                index = tm_updated_clubs.index(best_match_name)
                original_name = tm_clubs[index]
                team_id = tm_clubs_dict[original_name]
                tm_to_fotmob_mapping.loc[len(tm_to_fotmob_mapping)] = [team_id, row['team_id'], original_name, fotmob_club_name, 'matched']
                continue

            # Try matching with the last word of the club name
            tm_updated_clubs = [f"{club.split()[-1]}" for club in tm_clubs_cleaned]
            best_match_name, score = process.extractOne(fotmob_club_name_cleaned, tm_updated_clubs, scorer=fuzz.token_sort_ratio)
            if score > 99:
                print(f"Matched '{fotmob_club_name}' with '{best_match_name}' (Score: {score})")
                index = tm_updated_clubs.index(best_match_name)
                original_name = tm_clubs[index]
                team_id = tm_clubs_dict[original_name]
                tm_to_fotmob_mapping.loc[len(tm_to_fotmob_mapping)] = [team_id, row['team_id'], original_name, fotmob_club_name, 'matched']
                continue

            # Try removing the last word of the club name and matching again
            tm_updated_clubs = [f"{' '.join(club.split()[:-1])}" if len(club.split()) > 1 else club for club in tm_clubs_cleaned]
            best_match_name, score = process.extractOne(fotmob_club_name_cleaned, tm_updated_clubs, scorer=fuzz.token_sort_ratio)
            if score > 99:
                print(f"Matched '{fotmob_club_name}' with '{best_match_name}' (Score: {score})")
                index = tm_updated_clubs.index(best_match_name)
                original_name = tm_clubs[index]
                team_id = tm_clubs_dict[original_name]
                tm_to_fotmob_mapping.loc[len(tm_to_fotmob_mapping)] = [team_id, row['team_id'], original_name, fotmob_club_name, 'matched']
                continue

            # Try removing the first word of the club name and matching again
            tm_updated_clubs = [f"{' '.join(club.split()[1:])}" if len(club.split()) > 1 else club for club in tm_clubs_cleaned]
            best_match_name, score = process.extractOne(fotmob_club_name_cleaned, tm_updated_clubs, scorer=fuzz.token_sort_ratio)
            if score > 99:
                print(f"Matched '{fotmob_club_name}' with '{best_match_name}' (Score: {score})")
                index = tm_updated_clubs.index(best_match_name)
                original_name = tm_clubs[index]
                team_id = tm_clubs_dict[original_name]
                tm_to_fotmob_mapping.loc[len(tm_to_fotmob_mapping)] = [team_id, row['team_id'], original_name, fotmob_club_name, 'matched']
                continue
            
            tm_updated_clubs = [f"{' '.join(club.split()[0:2:2])}" if len(club.split()) > 2 else club for club in tm_clubs_cleaned]
            best_match_name, score = process.extractOne(fotmob_club_name_cleaned, tm_updated_clubs, scorer=fuzz.token_sort_ratio)
            if score > 99:
                print(f"Matched '{fotmob_club_name}' with '{best_match_name}' (Score: {score})")
                index = tm_updated_clubs.index(best_match_name)
                original_name = tm_clubs[index]
                team_id = tm_clubs_dict[original_name]
                tm_to_fotmob_mapping.loc[len(tm_to_fotmob_mapping)] = [team_id, row['team_id'], original_name, fotmob_club_name, 'matched']
                continue
            
            # Check if the Fotmob club name is a substring of the best match name
            if fotmob_club_name in first_best_match:
                print(f"Matched '{fotmob_club_name}' with '{first_best_match}' (Score: {score})")
                team_id = tm_clubs_dict[tm_clubs_cleaned[first_best_match]]
                tm_to_fotmob_mapping.loc[len(tm_to_fotmob_mapping)] = [team_id, row['team_id'], tm_clubs_cleaned[first_best_match], fotmob_club_name, 'substring']
                continue

            print(f"No good match for '{fotmob_club_name}' (Best match: '{best_match_name}', Score: {score})")
            index = tm_updated_clubs.index(best_match_name)
            original_name = tm_clubs[index]
            team_id = tm_clubs_dict[original_name]
            tm_to_fotmob_mapping.loc[len(tm_to_fotmob_mapping)] = [team_id, row['team_id'], original_name, fotmob_club_name, 'unmatched']

    tm_to_fotmob_mapping.to_csv(os.path.join('data', 'raw', 'mapped_clubs.csv'), index=False)
    return tm_to_fotmob_mapping


EQUIVALENT_NAMES = {
    "Daniel": ["Dan", "Danny", "Dani"],
    "Matthew": ["Matt", "Matty", "Mattie"],
    "Joshua": ["Josh"],
    "Josh": ["Joshua"],
    "Joseph": ["Joe"],
    "Andrew": ["Andy"],
    "Andy": ["Andrew"],
    "Alexander": ["Alex"],
    "Benjamin": ["Ben"],
    "William": ["Will", "Willy"],
    "Dan": ["Danny"],
    "Max": ["Maximilian"],
    "Robert": ["Rob", "Robbie"],
    "Thomas": ["Tom"],
    "Tomas": ["Tommy"],
    "Ollie": ["Oliver"],
    "Oliver": ["Ollie"],
    "Odel": ["Odeluga"],
    "Alistair": ["Ali"],
    "Olutayo": ["Tayo"],
    "Ajibola": ["Aji"],
    "Nathaniel": ["Nat"],
    "Michael": ["Mikey"],
    "Gregory": ["Greg"],
    "Omotayo": ["Tayo"],
    "Bradley": ["Brad"],
    "Tobias": ["Toby"],
    "Dominic": ["Dom"],
    "Nikola": ["Nik"],
    "Adedeji": ["Deji"],
    "Jonathan": ["Jon", "Johnny", "Jonny"],
    "Babajide": ["Baba"],
    "Edward": ["Ed", "Eddie"],
    "Mitchell": ["Mitch"],
    "Kelland": ["Kell"],
    "Rodney": ["Rod"],
    "Zachary": ["Zach"],
    "Cheyenne": ["Chey"],
    "Douglas": ["Doug"],
    "Shaqai": ["Shaq"],
    "Malvind": ["Mal"],
    "Samuel": ["Sam"],
    "Gaga": ["Gabriel"],
    "Chibby": ["Chibuzo"],
    "Afolami": ["Fola"],
    "Zac": ["Zach"],
    "Bubbacar": ["Buba"],
    "Wes": ["Wesley"],
    "Valentino": ["Tino"],
    "Carlos": ["Charly"],
    "Solomon": ["Sol"],
    "Thelonius": ["Theo"],
    "Bahereba": ["Herba"],
    "Antoine": ["Anto"],
    "Aboubakar": ["Abou"],
    "Abde": ["Abdessamad", "Abderrahman"],
    "Abdelkabir": ["Abdel"],
    "Enrique": ["Kike"],
    "Ismael": ["Isma"],
    "Redruello": ["Redru"],
    "Petxarroman": ["Petxa"],
    "Arnucio": ["Arnu"],
    "Rafael": ["Rafa"],
    "Antonio": ["Toni"],
    "Yannmael": ["Yann"],
    "Alejandro": ["Ale"],
    "Isaac": ["Iza"],
    "Pablo": ["Rai"]
}

NICKNAME_LOOKUP = {}
for formal_name, nicknames in EQUIVALENT_NAMES.items():
    NICKNAME_LOOKUP.setdefault(formal_name, set()).update(nicknames)
    for nickname in nicknames:
        NICKNAME_LOOKUP.setdefault(nickname, set()).add(formal_name)


def _normalize_name(name: str) -> str:
    return " ".join(unidecode(str(name)).split())


def _generate_name_variants(name: str, allow_permutations: bool = False) -> list[str]:
    # Build progressively shorter name variants by removing one or more words.
    # When allow_permutations is enabled, also try reordered tokens from those subsets.
    tokens = _normalize_name(name).split()
    if not tokens:
        return []

    variants = []
    seen = set()

    def add_variant(candidate_tokens):
        candidate = " ".join(candidate_tokens)
        if candidate and candidate not in seen:
            seen.add(candidate)
            variants.append(candidate)

    add_variant(tokens)

    for size in range(len(tokens) - 1, 0, -1):
        for token_indexes in combinations(range(len(tokens)), size):
            subset = [tokens[index] for index in token_indexes]
            add_variant(subset)
            if allow_permutations and len(subset) > 1:
                for permuted_subset in permutations(subset):
                    add_variant(permuted_subset)

    if allow_permutations and len(tokens) > 1:
        for permuted_tokens in permutations(tokens):
            add_variant(permuted_tokens)

    return variants


def _generate_nickname_variants(name: str) -> list[str]:
    # Expand a name by swapping formal names for nicknames and vice versa.
    tokens = _normalize_name(name).split()
    if not tokens:
        return []

    variants = []
    seen = set()
    stack = [tuple(tokens)]

    while stack:
        current = stack.pop()
        candidate = " ".join(current)
        if candidate in seen:
            continue

        seen.add(candidate)
        variants.append(candidate)

        for index, token in enumerate(current):
            for replacement in NICKNAME_LOOKUP.get(token, set()):
                if replacement == token:
                    continue
                next_tokens = list(current)
                next_tokens[index] = replacement
                stack.append(tuple(next_tokens))

    return variants


def _extract_best_match(query: str, choices: list[str]):
    # Return the single strongest fuzzy match for a query against a candidate list.
    if not query or not choices:
        return None, None

    result = process.extractOne(query, choices, scorer=fuzz.token_sort_ratio)
    if result is None:
        return None, None

    return result

def merge_players_fallback():
    club_mapping_df = pd.read_csv(os.path.join('data', 'raw', 'total', 'mapped_clubs_TOTAL.csv'))
    # pprint(club_mapping_df)
    club_map = {row['tm_team_id']: row['fotmob_team_id'] for _, row in club_mapping_df.iterrows()}

    df_tm_players = get_transfermarkt_player_ids() # team_id, tmid, player

    df_fotmob_players = pd.read_csv(os.path.join('data', 'raw', 'test.csv')) # plafotmob_id, team_id, name, dob, height_cm, preferred_foot, country, positions
    tm_to_fotmob_mapping = pd.DataFrame(columns=['tm_player_id', 'fotmob_player_id', 'fotmob_name', 'tm_name', 'status'])

    all_tm_players = df_tm_players['player'].tolist()
    all_tm_players_list = [_normalize_name(name) for name in all_tm_players]

    matched = nickname_matched = unmatched = 0

    def append_mapping(tm_player_id, fotmob_player_id, fotmob_name, tm_name, status):
        tm_to_fotmob_mapping.loc[len(tm_to_fotmob_mapping)] = [
            tm_player_id,
            fotmob_player_id,
            fotmob_name,
            tm_name,
            status,
        ]

    for _, row in df_fotmob_players.iterrows(): # iterate over fotmob players in the club
        fotmob_name = row['name']
        fotmob_name_cleaned = _normalize_name(fotmob_name)

        best_candidate = {
            'score': -1,
            'tm_player_id': None,
            'tm_name': None,
        }

        def remember_candidate(candidate_name: str):
            best_match_name, score = _extract_best_match(candidate_name, all_tm_players_list)
            if score is None or best_match_name is None:
                return None, None

            tm_player_name = all_tm_players[all_tm_players_list.index(best_match_name)]
            tm_player_id = df_tm_players[df_tm_players['player'] == tm_player_name]['tmid'].values[0]
            if score > best_candidate['score']:
                best_candidate['score'] = score
                best_candidate['tm_player_id'] = tm_player_id
                best_candidate['tm_name'] = tm_player_name
            return best_match_name, score

        # 1. Direct fuzzy match on the raw FotMob name.
        best_match_name, score = remember_candidate(fotmob_name_cleaned)
        if score is not None and score > 95:
            if (df_tm_players['player'] == best_candidate['tm_name']).sum() <= 1:
                print(f"Matched '{fotmob_name_cleaned}' with '{best_candidate['tm_name']}' (Score: {score})")
                append_mapping(best_candidate['tm_player_id'], row['fotmob_id'], row['name'], best_candidate['tm_name'], 'fallback')
                matched += 1
                continue
            else:
                print(f"Multiple Transfermarkt players found for '{best_candidate['tm_name']}'. Skipping match.")
                append_mapping(best_candidate['tm_player_id'], row['fotmob_id'], row['name'], best_candidate['tm_name'], 'multiple_matches')
                unmatched += 1
                continue
        else:
            print(f"No good match for '{fotmob_name_cleaned}' (Best match: '{best_match_name}', Score: {score})")
            append_mapping(None, row['fotmob_id'], row['name'], None, 'unmatched')
            unmatched += 1

    tm_to_fotmob_mapping.to_csv(os.path.join('data', 'raw', 'mapped_players_fallback.csv'), index=False)


def merge_players():
    """
        Merge Transfermarkt player IDs with Fotmob player IDs using fuzzy string matching.
        Inputs:
            Transfermarkt player IDs
            Fotmob player IDs
        Output:
            Dictionary mapping Transfermarkt tmid to Fotmob player_id
    """
    club_mapping_df = pd.read_csv(os.path.join('data', 'raw', 'total', 'mapped_clubs_TOTAL.csv'))
    # pprint(club_mapping_df)
    club_map = {row['tm_team_id']: row['fotmob_team_id'] for _, row in club_mapping_df.iterrows()}

    df_tm_players = get_transfermarkt_player_ids() # team_id, tmid, player

    df_fotmob_players = pd.read_csv(os.path.join('data', 'raw', 'fotmob_players_info.csv')) # plafotmob_id, team_id, name, dob, height_cm, preferred_foot, country, positions
    tm_to_fotmob_mapping = pd.DataFrame(columns=['tm_player_id', 'fotmob_player_id', 'fotmob_name', 'tm_name', 'status'])

    all_tm_players = df_tm_players['player'].tolist()
    all_tm_players_list = [_normalize_name(name) for name in all_tm_players]

    matched = nickname_matched = unmatched = 0

    def append_mapping(tm_player_id, fotmob_player_id, fotmob_name, tm_name, status):
        tm_to_fotmob_mapping.loc[len(tm_to_fotmob_mapping)] = [
            tm_player_id,
            fotmob_player_id,
            fotmob_name,
            tm_name,
            status,
        ]

    for tm_id, fotmob_id in club_map.items(): # iterate over clubs
        print('='*50)
        print(tm_id, fotmob_id)
        df_temp_tm = df_tm_players[df_tm_players['team_id'] == tm_id]
        df_temp_fotmob = df_fotmob_players[df_fotmob_players['team_id'] == fotmob_id]
        tm_players = df_temp_tm['player'].tolist()
        tm_players_cleaned = {_normalize_name(name): name for name in tm_players}
        tm_players_dict = {row['player']: row['tmid'] for _, row in df_temp_tm.iterrows()}
        tm_players_list = list(tm_players_cleaned.keys())
        # Precompute all Transfermarkt-side variants once per club so the per-player loop stays flat.
        tm_variant_lookup = {}
        for tm_name in tm_players:
            for variant in _generate_name_variants(tm_name, allow_permutations=True):
                tm_variant_lookup.setdefault(variant, tm_name)

        tm_variant_list = list(tm_variant_lookup.keys())

        for _, row in df_temp_fotmob.iterrows(): # iterate over fotmob players in the club
            fotmob_name = row['name']
            fotmob_name_cleaned = _normalize_name(fotmob_name)

            fotmob_club = row['team_id']

            print(fotmob_name_cleaned, fotmob_club)

            best_candidate = {
                'score': -1,
                'tm_player_id': None,
                'tm_name': None,
            }

            def remember_candidate(candidate_name: str):
                best_match_name, score = _extract_best_match(candidate_name, tm_players_list)
                if score is None or best_match_name is None:
                    return None, None

                tm_player_name = tm_players_cleaned[best_match_name]
                tm_player_id = tm_players_dict[tm_player_name]
                if score > best_candidate['score']:
                    best_candidate['score'] = score
                    best_candidate['tm_player_id'] = tm_player_id
                    best_candidate['tm_name'] = tm_player_name
                return best_match_name, score

            # 1. Direct fuzzy match on the raw FotMob name.
            best_match_name, score = remember_candidate(fotmob_name_cleaned)
            if score is not None and score > 95:
                append_mapping(best_candidate['tm_player_id'], row['fotmob_id'], row['name'], best_candidate['tm_name'], 'matched')
                matched += 1
                continue

            # 2. Try nickname substitutions in both directions, then use the first strong hit.
            nickname_found = False
            for nickname_candidate in _generate_nickname_variants(fotmob_name_cleaned):
                best_match_name, score = remember_candidate(nickname_candidate)
                if score is not None and score > 95:
                    append_mapping(best_candidate['tm_player_id'], row['fotmob_id'], row['name'], best_candidate['tm_name'], 'nickname')
                    matched += 1
                    nickname_matched += 1
                    nickname_found = True
                    print(f"NICKNAME MATCH: Matched '{fotmob_name_cleaned}' (as '{nickname_candidate}') with '{best_match_name}' (Score: {score})")
                    break
            if nickname_found:
                continue

            # 3. Reduce the FotMob name by removing one or more words and retry.
            subset_found = False
            for subset_candidate in _generate_name_variants(fotmob_name_cleaned):
                if subset_candidate == fotmob_name_cleaned:
                    continue
                best_match_name, score = remember_candidate(subset_candidate)
                if score is not None and score > 95:
                    append_mapping(best_candidate['tm_player_id'], row['fotmob_id'], row['name'], best_candidate['tm_name'], 'matched')
                    matched += 1
                    subset_found = True
                    break
            if subset_found:
                continue

            # 4. If that still fails, try all generated Transfermarkt-side permutations.
            best_match_name, score = _extract_best_match(fotmob_name_cleaned, tm_variant_list)
            if score is not None and score > 95:
                tm_player_name = tm_variant_lookup[best_match_name]
                tm_player_id = tm_players_dict[tm_player_name]
                append_mapping(tm_player_id, row['fotmob_id'], row['name'], tm_player_name, 'matched')
                matched += 1
                continue
            if score is not None and score > best_candidate['score']:
                tm_player_name = tm_variant_lookup[best_match_name]
                best_candidate['score'] = score
                best_candidate['tm_player_id'] = tm_players_dict[tm_player_name]
                best_candidate['tm_name'] = tm_player_name

            # Keep the strongest TM candidate we saw, even when the row stays unmatched.
            append_mapping(best_candidate['tm_player_id'], row['fotmob_id'], row['name'], best_candidate['tm_name'], 'unmatched')
            unmatched += 1

    print(f"Matched: {matched}, Nickname: {nickname_matched}, Unmatched: {unmatched}")        
    tm_to_fotmob_mapping.to_csv(os.path.join('data', 'raw', 'mapped_players.csv'), index=False)
    return tm_to_fotmob_mapping


# Live Transfermarkt API price lookup, replaced by the local export in get_all_players_prices().
# def get_player_price(tm_id: int = 937958):
#     url = f"https://tmapi.transfermarkt.technology/players?ids[]={tm_id}"
#     headers = {
#         "accept": "*/*",
#         "accept-encoding": "gzip, deflate, br",
#         "accept-language": "en-US,en;q=0.9",
#         "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
#     }

#     print(f"Connecting to user-facing endpoint: {url}")
#     response = requests.get(url, headers=headers)
#     if response.status_code != 200:
#         print(f"Error fetching player price for ID {tm_id}")
#         return None
#     json = response.json()
#     try:
#         value = json['data'][0]['marketValueDetails']['current']['value']
#     except (KeyError, IndexError):
#         print(f"Error extracting player price for ID {tm_id}")
#         return None
#     return value

# def _get_single_player_price(player_data):
#     player_id, tm_id = player_data
#     try:
#         price = get_player_price(tm_id)
#         print(price)
#         if price is None:
#             print(f"Failed: {player_id} (ID: {tm_id}) - No data returned.")
#         return player_id, price
#     except Exception as e:
#         print(f"Error: {player_id} (ID: {tm_id}) - {e}")
#         return None


def get_all_players_prices():
    """
        Look up each mapped player's current market value in the local Transfermarkt export
        (data/raw/transfermarkt/players.csv) via the FotMob -> Transfermarkt player mapping.
        Only confidently matched players (status 'matched' or 'nickname') get a value.
        Output: data/raw/transfermarkt_players_values.csv with columns player_id (FotMob ID), transfermarkt_value
    """
    mapped_df = pd.read_csv(os.path.join('data', 'raw', 'mapped_players.csv'))
    mapped_df = mapped_df[mapped_df['tm_player_id'].notna()]
    if 'status' in mapped_df.columns:
        mapped_df = mapped_df[mapped_df['status'].isin(['matched', 'nickname'])]

    df_tm = pd.read_csv(os.path.join(TRANSFERMARKT_DIR, 'players.csv'), usecols=['player_id', 'market_value_in_eur'])
    tm_values = dict(zip(df_tm['player_id'], df_tm['market_value_in_eur']))

    out_df = pd.DataFrame({
        'player_id': mapped_df['fotmob_player_id'].astype(int),
        'transfermarkt_value': mapped_df['tm_player_id'].astype(int).map(tm_values),
    }).drop_duplicates(subset=['player_id'], keep='first')

    out_file_path = os.path.join('data', 'raw', 'transfermarkt_players_values.csv')
    out_df.to_csv(out_file_path, index=False)
    print(f"Saved {out_df['transfermarkt_value'].notna().sum()}/{len(out_df)} player values to {out_file_path}")
    return out_df


def get_player_info(fotmob_id: int = 292462):
    """
    Get detailed player information for a given Fotmob player ID
    Input:
        fotmob_id: Fotmob player ID (int)
        team_id: Fotmob team ID (int)
    Output:
        tuple: (fotmob_id, club_id, name, date_of_birth, height_in_cm, preferred_foot, country_of_citizenship, positions)
    """
    # price = get_player_price(tm_id)
    url = f"https://www.fotmob.com/api/data/playerData?id={fotmob_id}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    print(f"Connecting to user-facing endpoint: {url}")

    response = requests.get(url, headers=headers)
    if response.status_code != 200:
        print(f"HTTP Connection failed: {response.status_code}")
        return None

    json = response.json()
    name = json['name']
    dob = json['birthDate']['utcTime']

    height_cm = None
    foot = None
    country = None

    player_info = json['playerInformation']
    for info in player_info:
        if info['title'] == "Height":
            height_cm = info['value']['numberValue']
        elif info['title'] == "Preferred foot":
            foot = info['value']['key']
        elif info['title'] == "Country":
            country = info['value']['fallback']
    
    primary_position = POSITION_MAP[json['positionDescription']['primaryPosition']['label']] if json['positionDescription']['primaryPosition']['label'] in POSITION_MAP.keys() else json['positionDescription']['primaryPosition']['label']
    try:
        position_info = json['positionDescription']['nonPrimaryPositions']
    except KeyError:
        position_info = []
    alt_positions = []
    for p in position_info:
        alt_positions.append(POSITION_MAP[p['label']] if p['label'] in POSITION_MAP.keys() else p['label'])
    all_positions = [primary_position] + alt_positions
    positions = ','.join(all_positions)
    team_id = json['primaryTeam']['teamId']
    return (fotmob_id, team_id, name, dob, height_cm, foot, country, positions)


def _process_single_player_info(player_data):
    fotmob_id, name, season_type = player_data
    try:
        player_info = get_player_info(fotmob_id=fotmob_id)
        if player_info is None:
            print(f"Failed: (Fotmob ID: {fotmob_id}) - No data returned.")
        return player_info
    except Exception as e:
        print(f"Error: (Fotmob ID: {fotmob_id}) - {e}")
        return None
    
def get_all_players_info():
    # df_mapped = pd.read_csv(os.path.join('data', 'raw', 'mapped_players.csv'))
    # players_list = [(row['fotmob_player_id'], row['tm_player_id'], row['team_id'], row['player']) for _, row in df_mapped.iterrows()]

    df_mapped = pd.read_csv(os.path.join('data', 'raw', 'fotmob_players_ids.csv'))
    players_list = [(row['player_id'], row['name'], row['season_type']) for _, row in df_mapped.iterrows()]

    processed_ids = set()
    if os.path.exists(os.path.join('data', 'raw', 'fotmob_players_info.csv')):
        try:
            existing_df = pd.read_csv(os.path.join('data', 'raw', 'fotmob_players_info.csv'), usecols=['player_id'])
            processed_ids = set(existing_df['player_id'].dropna())
            print(f"Found {len(processed_ids)} already processed players. Skipping them...")
        except Exception as e:
            print(f"Error reading existing file: {e}")

    players_to_fetch = [p for p in players_list if p[0] not in processed_ids]

    if not players_to_fetch:
        print("All players have already been processed.")
        return pd.read_csv(os.path.join('data', 'raw', 'fotmob_players_info.csv'))
    
    max_workers = 10
    print(f"Starting parallel processing with {max_workers} workers...")

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_player = {executor.submit(_process_single_player_info, player): player for player in players_to_fetch}

        for future in as_completed(future_to_player):
            stats = future.result()

            if stats is not None:
                write_header = not os.path.exists(os.path.join('data', 'raw', 'fotmob_players_info.csv'))
                pd.DataFrame([stats], columns=['fotmob_id', 'team_id', 'name', 'dob', 'height_cm', 'preferred_foot', 'country', 'positions']).to_csv(
                    os.path.join('data', 'raw', 'fotmob_players_info.csv'), 
                    mode='a', 
                    header=write_header, 
                    index=False
                )
                print(f"Successfully processed: {stats[2]} (ID: {stats[0]})")
    print("All players processed. Data saved to data/raw/fotmob_players_info.csv")
    return pd.read_csv(os.path.join('data', 'raw', 'fotmob_players_info.csv'))


# Season stats come from the public player page (https://www.fotmob.com/players/<id>):
# the stats sit in its __NEXT_DATA__ JSON. robots.txt allows these pages; /api/ is disallowed.
NEXT_DATA = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)

# Season names that count as "this season" (two-year and one-year formats).
CURRENT_SEASONS = {"2026/2027", "2026"}

# Output column -> FotMob stat id. FotMob's "per90" field holds the exact value;
# for percentages and top speed it is the value itself.
STAT_COLUMNS = {
    "npxg_per_90": "non_penalty_xg",
    "shots_per_90": "shots",
    "sot_per_90": "ShotsOnTarget",
    "headed_shots_per_90": "headed_shots",
    "top_speed": "physical_metrics_topspeed",
    "distance_covered_per_90": "physical_metrics_distance_covered",
    "running_distance_per_90": "physical_metrics_running",
    "sprint_distance_per_90": "physical_metrics_sprinting",
    "sprints_per_90": "physical_metrics_number_of_sprints",
    "xa_per_90": "expected_assists",
    "succ_pass_per_90": "successful_passes",
    "succ_pass_rate": "successful_passes_accuracy",
    "acc_long_balls_per_90": "long_balls_accurate",
    "succ_long_balls_rate": "long_ball_succeeeded_accuracy",
    "chances_created_per_90": "chances_created",
    "big_chances_created_per_90": "big_chance_created_team_title",
    "succ_crosses_per_90": "crosses_succeeeded",
    "succ_crosses_rate": "crosses_succeeeded_accuracy",
    "succ_dribbles_per_90": "dribbles_succeeded",
    "succ_dribbles_rate": "won_contest_subtitle",
    "duels_won_per_90": "duel_won",
    "duels_won_rate": "duel_won_percent",
    "aerials_won_per_90": "aerials_won",
    "aerials_won_rate": "aerials_won_percent",
    "touches_per_90": "touches",
    "touches_opp_box_per_90": "touches_opp_box",
    "dispossessed_per_90": "dispossessed",
    "fouls_won_per_90": "fouls_won",
    "defcon_per_90": "defensive_actions",
    "tackles_per_90": "matchstats.headers.tackles",
    "interceptions_per_90": "interceptions",
    "blocks_per_90": "blocked_shots",
    "fouls_committed_per_90": "fouls",
    "recoveries_per_90": "recoveries",
    "poss_won_final_3rd_per_90": "poss_won_att_3rd_team_title",
    "succ_dribbles_def_per_90": "dribbled_past",
    "clearances_per_90": "clearances",
    "goals_per_90": "goals",
    "xg_per_90": "expected_goals",
    "xgot_per_90": "expected_goals_on_target",
    "penalty_goals_per_90": "goals_subtitle",
    "assists_per_90": "assists",
    "line_breaking_passes_per_90": "line_breaking_passes",
    "penalties_won_per_90": "penalty_won_title",
    "clean_sheets_per_90": "clean_sheet_team_title",
    "goals_conceded_on_pitch_per_90": "goals_conceded_while_on_pitch",
    "xg_against_on_pitch_per_90": "expected_goals_against_while_on_pitch",
    "penalties_conceded_per_90": "penalty_conceded_title",
    "yellow_cards_per_90": "yellow_cards",
    "red_cards_per_90": "red_cards",
}
STAT_NAMES = {stat_id: column for column, stat_id in STAT_COLUMNS.items()}

# FotMob stat id -> output column, for stats kept as season values instead of per 90
SEASON_TOTALS = {
    "minutes_played": "minutes_played",
    "matches_uppercase": "matches",
    "player_started_matches": "starts",
    "rating": "rating",
}

RAW_STATS_PATH = os.path.join('data', 'raw', 'fotmob_players_all_stats.jsonl')
ALL_STATS_PATH = os.path.join('data', 'raw', 'fotmob_players_all_stats.csv')


def _fetch_player_page_data(player_id: int, retries: int = 4):
    """
        Download a FotMob player page and return the player JSON embedded in it.
        Retries transport errors and bad pages with backoff; on 403/429 waits for
        Retry-After (or 60s per attempt) before trying again.
        Output: dict of player data, or None if the page could not be read.
    """
    url = f"https://www.fotmob.com/players/{player_id}"
    headers = {
        "accept-language": "en",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    error = None
    for attempt in range(retries):
        print(f"Connecting to user-facing endpoint: {url}")
        try:
            response = requests.get(url, headers=headers, timeout=30)
        except requests.RequestException as e:
            error = type(e).__name__
            time.sleep(2 ** attempt)
            continue

        if response.status_code in (403, 429):
            retry_after = response.headers.get("retry-after", "")
            wait = int(retry_after) if retry_after.isdigit() else 60 * (attempt + 1)
            print(f" {player_id}: HTTP {response.status_code}, waiting {wait}s")
            error = f"http {response.status_code}"
            time.sleep(wait)
            continue
        if response.status_code == 404:
            print(f" {player_id}: player page not found")
            return None

        match = NEXT_DATA.search(response.text) if response.status_code == 200 else None
        if match:
            data = json.loads(match[1])["props"]["pageProps"].get("data")
            if data and str(data.get("id")) == str(player_id):
                return data
            error = "page has no player data"
        else:
            error = f"http {response.status_code}"
        time.sleep(2 ** attempt)

    print(f" {player_id}: giving up after {retries} attempts ({error})")
    return None


def get_player_stats(player_id: int = 292462):
    """
        Get every stat FotMob shows for a player's current league season.
        Input:
            player_id: Fotmob player ID (int)
        Output:
            dict with the player's season, league, team, contract end and 'stats'
            ({stat id: {'value', 'per90', 'format'}}); a dict with 'skipped' for goalkeepers and
            players without detailed current-season stats; None if the page could not be read
    """
    data = _fetch_player_page_data(player_id)
    if data is None:
        return None

    season = (data.get("statSeasons") or [{}])[0]
    season_name = season.get("seasonName")
    league = (season.get("tournaments") or [{}])[0]
    first_season = data.get("firstSeasonStats") or {}

    items = list((first_season.get("topStatCard") or {}).get("items") or [])
    for section in (first_season.get("statsSection") or {}).get("items") or []:
        items.extend(section.get("items") or [])
    stats = {i["localizedTitleId"]: {"value": i.get("statValue"), "per90": i.get("per90"), "format": i.get("statFormat")}
             for i in items if i.get("localizedTitleId")}

    # Goalkeepers have no "shots" stat, so this also skips them.
    if season_name not in CURRENT_SEASONS or "shots" not in stats or not stats.get("minutes_played", {}).get("value"):
        return {"player_id": player_id, "skipped": f"season {season_name}, goalkeeper or no detailed stats"}

    return {
        "player_id": player_id,
        "season": season_name,
        "league_id": league.get("tournamentId"),
        "league_name": league.get("name"),
        "team_id": (data.get("primaryTeam") or {}).get("teamId"),
        "contract_end": (data.get("contractEnd") or {}).get("utcTime"),
        "stats": stats,
    }


def _process_single_player_stats(player_id):
    """Helper function to process a single player for the thread pool."""
    try:
        return get_player_stats(player_id=int(player_id))
    except Exception as e:
        print(f"Error: (ID: {player_id}) - {e}")
        return None


def _read_stats_records():
    """Read the raw stats file, ignoring a last line cut short by an interrupted run."""
    records = []
    if os.path.exists(RAW_STATS_PATH):
        with open(RAW_STATS_PATH, encoding='utf-8') as f:
            for line in f:
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return records


def get_all_players_stats(player_ids=None):
    """
        Scrape the given players (default: everyone in fotmob_players_ids.csv) and build
        fotmob_players_all_stats.csv.
        Each page is saved as one line of RAW_STATS_PATH, so an interrupted run resumes where it
        stopped. Delete that file to scrape everything again.
    """
    if player_ids is None:
        player_ids = pd.read_csv(os.path.join('data', 'raw', 'fotmob_players_ids.csv'))['player_id']
    done = {r['player_id'] for r in _read_stats_records()}
    players_to_fetch = [p for p in dict.fromkeys(int(p) for p in player_ids) if p not in done]
    print(f"{len(done)} players already processed, {len(players_to_fetch)} to fetch")

    failed = 0
    with ThreadPoolExecutor(max_workers=10) as executor, open(RAW_STATS_PATH, 'a', encoding='utf-8') as f:
        futures = [executor.submit(_process_single_player_stats, p) for p in players_to_fetch]
        for n, future in enumerate(as_completed(futures), start=1):
            record = future.result()
            if record is None:
                failed += 1
            else:
                f.write(json.dumps(record, ensure_ascii=False) + '\n')
                f.flush()
            if n % 500 == 0:
                print(f"Progress: {n}/{len(players_to_fetch)} ({failed} failed)")

    print(f"Scraping complete, {failed} pages could not be read (run again to retry them)")
    return build_players_stats_csv()


def _stat_column(stat_id: str, stat_format: str):
    """Column name for a stat: ours if it has one, otherwise built from FotMob's id."""
    if stat_id in STAT_NAMES:
        return STAT_NAMES[stat_id]
    name = re.sub(r'\W+', '_', stat_id).strip('_').lower()
    return f"{name}_rate" if stat_format == "percent" else f"{name}_per_90"


def build_players_stats_csv():
    """
        Turn the raw records into one row per player and one column per stat.
        A stat missing from a player's page stays empty: it is not the same as 0.
    """
    rows = []
    for record in _read_stats_records():
        if 'skipped' in record:
            continue
        row = {k: v for k, v in record.items() if k != 'stats'}
        for stat_id, stat in record['stats'].items():
            if stat_id in SEASON_TOTALS:
                row[SEASON_TOTALS[stat_id]] = pd.to_numeric(stat['value'], errors='coerce')
            else:
                row[_stat_column(stat_id, stat['format'])] = stat['per90']
        rows.append(row)

    df = pd.DataFrame(rows).drop_duplicates('player_id', keep='last')
    df.to_csv(ALL_STATS_PATH, index=False, encoding='utf-8')
    print(f"Saved {len(df)} players and {df.shape[1]} columns to {ALL_STATS_PATH}")
    return df


def get_all_players_contracts():
    """
        Contract end date for each scraped player: FotMob's date first, and Transfermarkt's when
        FotMob has none. Dates that have already passed are dropped.
        Run after get_all_players_stats().
        Output: data/raw/players_contracts.csv with columns player_id (FotMob ID), contract_end,
        contract_source, joined, last_contract_extension (empty for most players) and
        market_value_date (when Transfermarkt last set the value)
    """
    players = pd.DataFrame([(r['player_id'], r['contract_end']) for r in _read_stats_records() if 'stats' in r],
                           columns=['player_id', 'fotmob']).drop_duplicates('player_id', keep='last')

    mapped_df = pd.read_csv(os.path.join('data', 'raw', 'mapped_players.csv'))
    mapped_df = mapped_df[mapped_df['tm_player_id'].notna() & mapped_df['status'].isin(['matched', 'nickname'])]
    tm_ids = mapped_df.drop_duplicates('fotmob_player_id').set_index('fotmob_player_id')['tm_player_id']
    tm_columns = ['contract_expiration_date', 'joined', 'last_contract_extension', 'market_value_date']
    df_tm = pd.read_csv(os.path.join(TRANSFERMARKT_DIR, 'players.csv'), usecols=['player_id'] + tm_columns)
    df_tm = df_tm.drop_duplicates('player_id').set_index('player_id').reindex(players['player_id'].map(tm_ids))

    def future_dates(values):
        dates = pd.to_datetime(pd.Series(list(values), index=players.index), errors='coerce', utc=True).dt.tz_localize(None).dt.normalize()
        return dates.where(dates >= pd.Timestamp.today().normalize())

    fotmob = future_dates(players['fotmob'])
    transfermarkt = future_dates(df_tm['contract_expiration_date'])
    out_df = pd.DataFrame({
        'player_id': players['player_id'],
        'contract_end': fotmob.fillna(transfermarkt),
        'contract_source': None,
        'joined': df_tm['joined'].to_numpy(),
        'last_contract_extension': df_tm['last_contract_extension'].to_numpy(),
        'market_value_date': df_tm['market_value_date'].to_numpy(),
    })
    out_df.loc[transfermarkt.notna(), 'contract_source'] = 'transfermarkt'
    out_df.loc[fotmob.notna(), 'contract_source'] = 'fotmob'

    out_file_path = os.path.join('data', 'raw', 'players_contracts.csv')
    out_df.to_csv(out_file_path, index=False)
    print(f"Saved {out_df['contract_end'].notna().sum()}/{len(out_df)} contract dates to {out_file_path}")
    return out_df


# Team possession comes from each league's public stats page (https://www.fotmob.com/leagues/<id>/stats),
# whose __NEXT_DATA__ lists every season's stat files on data.fotmob.com (the page's own "see all" links).
FOTMOB_HEADERS = {
    "accept-language": "en",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}


def _get_league_stat_links(league_id: int):
    """
        Read the per-season stat links from a league's public stats page.
        If the newest season has no stats yet (the page then redirects to the overview),
        retry with the earlier seasons until a page lists them.
        Output: list of {"Name", "TournamentId", ...} dicts, newest season first, or [] if none.
    """
    url = f"https://www.fotmob.com/leagues/{league_id}/stats/league/teams"
    seasons = [None]
    tried = set()
    while seasons:
        season = seasons.pop(0)
        if season in tried:
            continue
        tried.add(season)
        print(f"Connecting to user-facing endpoint: {url}" + (f" (season {season})" if season else ""))
        try:
            response = requests.get(url, headers=FOTMOB_HEADERS, params={"season": season} if season else None, timeout=30)
        except requests.RequestException as e:
            print(f" league {league_id}: {type(e).__name__}")
            return []
        match = NEXT_DATA.search(response.text) if response.status_code == 200 else None
        if not match:
            print(f" league {league_id}: HTTP {response.status_code}, no page data")
            return []
        page = json.loads(match[1])["props"]["pageProps"]
        links = (page.get("stats") or {}).get("seasonStatLinks") or []
        if links:
            return links
        if season is None:
            seasons = list(page.get("allAvailableSeasons") or [])[1:3]
    return []


def get_team_possession(league_id: int = 47):
    """
        Get every team's average possession for a league's current season (see CURRENT_SEASONS).
        Leagues split into stages (Apertura/Clausura) list one stat file per stage under the
        same season name; those are merged, weighted by matches played.
        Input:
            league_id: Fotmob league ID (int)
        Output:
            DataFrame with 'league_id', 'season', 'team_id', 'team_name', 'matches_played'
            and 'avg_possession' (percent), or None if no current-season data was found
    """
    links = _get_league_stat_links(league_id)
    current = [l for l in links if l.get("Name") in CURRENT_SEASONS]
    if not current:
        print(f" league {league_id}: no current-season stats (seasons: {[l.get('Name') for l in links[:3]]})")
        return None

    season_name = current[0]["Name"]
    # Split leagues keep each stage in its own folder (stats/<id>/season/<tid>/Apertura/topstats.json).
    stat_dirs = list(dict.fromkeys(
        l.get("RelativePath", f"stats/{league_id}/season/{l['TournamentId']}/topstats.json").rsplit("/", 1)[0]
        for l in current if l["Name"] == season_name))

    rows = []
    for stat_dir in stat_dirs:
        url = f"https://data.fotmob.com/{stat_dir}/possession_percentage_team.json"
        print(f"Connecting to user-facing endpoint: {url}")
        try:
            response = requests.get(url, headers=FOTMOB_HEADERS, timeout=30)
        except requests.RequestException as e:
            print(f" league {league_id}: {type(e).__name__}")
            continue
        if response.status_code != 200:
            print(f" league {league_id}: HTTP {response.status_code} for {stat_dir}")
            continue
        for top_list in response.json().get("TopLists") or []:
            for team in top_list.get("StatList") or []:
                rows.append((team["TeamId"], team["ParticipantName"], team.get("MatchesPlayed") or 0, team["StatValue"]))

    if not rows:
        print(f" league {league_id}: no possession data for season {season_name}")
        return None

    df = pd.DataFrame(rows, columns=["team_id", "team_name", "matches_played", "avg_possession"])
    df["weighted"] = df["avg_possession"] * df["matches_played"].clip(lower=1)
    df["weight"] = df["matches_played"].clip(lower=1)
    df = df.groupby("team_id", as_index=False).agg(
        team_name=("team_name", "first"),
        matches_played=("matches_played", "sum"),
        weighted=("weighted", "sum"),
        weight=("weight", "sum"),
    )
    df["avg_possession"] = (df["weighted"] / df["weight"]).round(1)
    df.insert(0, "season", season_name)
    df.insert(0, "league_id", league_id)
    return df.drop(columns=["weighted", "weight"]).sort_values("avg_possession", ascending=False)


def get_all_team_possession():
    """
        Get every team's average possession for all leagues in the LEAGUES dictionary
        and save it to data/raw/fotmob_team_possession.csv
    """
    frames = []
    for league_id, (country_name, league_name) in LEAGUES.items():
        print(f"League: {league_name}, Country: {country_name}, league_id: {league_id}")
        df = get_team_possession(league_id=league_id)
        if df is not None:
            frames.append(df)
        time.sleep(1)

    if not frames:
        print("No possession data found.")
        return None
    df = pd.concat(frames, ignore_index=True)
    out_file_path = os.path.join('data', 'raw', 'fotmob_team_possession.csv')
    df.to_csv(out_file_path, index=False)
    print(f"Saved possession for {len(df)} teams from {df['league_id'].nunique()} leagues to {out_file_path}")
    return df


def join_value_and_info():
    df_values = pd.read_csv(os.path.join('data', 'raw', 'transfermarkt_players_values.csv'))
    df_info = pd.read_csv(os.path.join('data', 'raw', 'fotmob_players_info.csv'))

    df_values.fillna(0, inplace=True)

    # Merge on FotMob ID
    merged_df = pd.merge(df_info, df_values, left_on='fotmob_id', right_on='player_id', how='left')

    # Drop the redundant player_id column from df_values
    merged_df.drop(columns=['player_id'], inplace=True)

    # Save the merged DataFrame to a new CSV file
    merged_df.to_csv(os.path.join('data', 'raw', 'fotmob_players_full_info.csv'), index=False)
    print("Merged player info and values saved to data/raw/fotmob_players_full_info.csv")
    return merged_df



def run():
    # print("Getting all players IDs...")
    # get_all_players_ids()
    # print("Getting all players information...")
    # get_all_players_info()
    # print("Merging FotMob and Transfermarkt players...")
    # merge_players()
    # print("Getting all players prices...")
    # get_all_players_prices()
    # print("Combining player info and values...")
    # join_value_and_info()
    # print("Getting all players statistics...")
    # get_all_players_stats()
    # print("Getting all players' contract dates...")
    # get_all_players_contracts()
    print("Getting all teams' average possession...")
    get_all_team_possession()

if __name__ == "__main__":
    run()
    