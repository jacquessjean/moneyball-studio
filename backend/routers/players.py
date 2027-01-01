from fastapi import APIRouter, HTTPException, Depends, Query
from typing import AsyncGenerator
from asyncpg import Connection
from database import get_db_connection
from models import PlayerSummary, PlayerDetail, AlternateRole, Club, League, Country
import json
from roles import broad_role, specific_role, role_categories, role_positions, clean_position

router = APIRouter()

async def db_conn() -> AsyncGenerator[Connection, None]:
    async for conn in get_db_connection():
        yield conn

# All stat columns now live on the `players` table.
PLAYER_STAT_COLUMNS = (
    "minutes_played",
    "npxg_per90", "npxg_per_90_percentile", "npxg_percentile",
    "shots_per90", "shots_per_90_percentile", "shots_percentile",
    "shots_on_target_per90", "shots_on_target_per_90_percentile", "shots_on_target_percentile",
    "headed_shots_per90", "headed_shots_per_90_percentile", "headed_shots_percentile",
    "xa_per90", "xa_per_90_percentile", "xa_percentile",
    "chances_created_per90", "chances_created_per_90_percentile", "chances_created_percentile",
    "big_chances_created_per90", "big_chances_created_per_90_percentile", "big_chances_created_percentile",
    "successful_crosses_per90", "successful_crosses_per_90_percentile", "successful_crosses_percentile",
    "successful_cross_rate", "successful_cross_rate_percentile",
    "opposition_box_touches_per90", "opposition_box_touches_per_90_percentile", "opposition_box_touches_percentile",
    "successful_passes_per90", "successful_passes_per_90_percentile", "successful_passes_percentile",
    "successful_pass_rate", "successful_pass_rate_percentile",
    "accurate_long_balls_per90", "accurate_long_balls_per_90_percentile", "accurate_long_balls_percentile",
    "accurate_long_balls_rate", "accurate_long_balls_rate_percentile",
    "successful_dribbles_per90", "successful_dribbles_per_90_percentile", "successful_dribbles_percentile",
    "successful_dribble_rate", "successful_dribble_rate_percentile",
    "touches_per90", "touches_per_90_percentile", "touches_percentile",
    "dispossessed_per90", "dispossessed_per_90_percentile", "dispossessed_percentile",
    "fouls_won_per90", "fouls_won_per_90_percentile", "fouls_won_percentile",
    "duels_won_per90", "duels_won_per_90_percentile", "duels_won_percentile",
    "duel_success_rate", "duel_success_rate_percentile",
    "aerial_duels_won_per90", "aerial_duels_won_per_90_percentile", "aerial_duels_won_percentile",
    "aerial_duel_success_rate", "aerial_duel_success_rate_percentile",
    "tackles_per90", "tackles_per_90_percentile", "tackles_percentile",
    "interceptions_per90", "interceptions_per_90_percentile", "interceptions_percentile",
    "blocks_per90", "blocks_per_90_percentile", "blocks_percentile",
    "clearances_per90", "clearances_per_90_percentile", "clearances_percentile",
    "recoveries_per90", "recoveries_per_90_percentile", "recoveries_percentile",
    "possession_won_final_third_per90", "possession_won_final_third_per_90_percentile", "possession_won_final_third_percentile",
    "dribbled_past_per90", "dribbled_past_per_90_percentile", "dribbled_past_percentile",
    "fouls_committed_per90", "fouls_committed_per_90_percentile", "fouls_committed_percentile",
    "defcon_per90", "defcon_per_90_percentile", "defcon_percentile",
    "goals_per90", "goals_per_90_percentile", "goals_percentile",
    "xg_per90", "xg_per_90_percentile", "xg_percentile",
    "xgot_per90", "xgot_per_90_percentile", "xgot_percentile",
    "penalty_goals_per90", "penalty_goals_per_90_percentile", "penalty_goals_percentile",
    "penalties_won_per90", "penalties_won_per_90_percentile", "penalties_won_percentile",
    "assists_per90", "assists_per_90_percentile", "assists_percentile",
    "line_breaking_passes_per90", "line_breaking_passes_per_90_percentile", "line_breaking_passes_percentile",
    "clean_sheets_per90", "clean_sheets_per_90_percentile", "clean_sheets_percentile",
    "goals_conceded_on_pitch_per90", "goals_conceded_on_pitch_per_90_percentile", "goals_conceded_on_pitch_percentile",
    "xg_against_on_pitch_per90", "xg_against_on_pitch_per_90_percentile", "xg_against_on_pitch_percentile",
    "yellow_cards_per90", "yellow_cards_per_90_percentile", "yellow_cards_percentile",
    "red_cards_per90", "red_cards_per_90_percentile", "red_cards_percentile",
    "penalties_conceded_per90", "penalties_conceded_per_90_percentile", "penalties_conceded_percentile",
)

# Dates shown on the player page only
PLAYER_DATE_COLUMNS = ("contract_end", "joined", "last_contract_extension", "market_value_date")


def _stat_select(alias: str) -> str:
    cols = ", ".join(f"{alias}.{c}" for c in PLAYER_STAT_COLUMNS)
    return cols


def _build_player(row, include_detail: bool = False):
    stat_data = {c: row[c] for c in PLAYER_STAT_COLUMNS}
    player_data = dict(
        id=row["id"],
        name=row["name"],
        country=Country(id=row["country_id"], name=row["country_name"], flag_url=row["country_flag_url"]) if row["country_name"] else None,
        category=broad_role(row["main_position"]),
        role=specific_role(row["main_position"]),
        main_position=clean_position(row["main_position"]),
        alternate_positions=list(row.get("alternate_positions") or []),
        alternate_roles=[AlternateRole(**ar) for ar in (json.loads(row["alternate_roles"]) if isinstance(row.get("alternate_roles"), str) else row.get("alternate_roles") or [])],
        age=int(row["age"]) if row.get("age") else None,
        current_market_value_eur=row["current_market_value_eur"],
        club=Club(
            id=row["club_id"],
            name=row["club_name"],
            logo_url=row["club_logo_url"],
            league=League(
                id=row["league_id"],
                name=row["league_name"],
                logo_url=row["league_logo_url"],
                country=Country(
                    id=row["league_country_id"],
                    name=row["league_country_name"],
                    flag_url=row["league_country_flag_url"]
                ) if row.get("league_country_name") else None
            ) if row.get("league_name") else None
        ) if row.get("club_name") else None,
        photo_url=row["photo_url"],
        umap_x=row.get("umap_x"),
        umap_y=row.get("umap_y"),
        **stat_data,
    )
    if include_detail:
        player_data.update(
            date_of_birth=str(row["date_of_birth"]) if row.get("date_of_birth") else None,
            preferred_foot=row.get("preferred_foot"),
            height_cm=row.get("height_cm"),
            matches=row["matches"],
            starts=row["starts"],
            rating=row["rating"],
            **{c: str(row[c]) if row[c] else None for c in PLAYER_DATE_COLUMNS},
        )
    return player_data


@router.get("/", response_model=list[PlayerSummary])
async def list_players(
    season: str = Query("2024/2025"),
    category: str | None = Query(None, description="Attack, Midfield, Defender"),
    country_id: int | None = Query(None),
    club_id: int | None = Query(None),
    conn: Connection = Depends(db_conn)
):
    filters = []
    args = []
    idx = 1

    if category:
        labels = role_categories(category)
        codes = role_positions(category)
        filters.append(
            f"(LOWER(p.main_position) = ANY(${idx}::text[])"
            f" OR UPPER(p.main_position) = ANY(${idx + 1}::text[]))"
        )
        args.append(labels)
        args.append(codes)
        idx += 2

    if country_id:
        filters.append(f"co.id = ${idx}")
        args.append(country_id)
        idx += 1

    if club_id:
        filters.append(f"cl.id = ${idx}")
        args.append(club_id)
        idx += 1

    where = " AND ".join(filters) if filters else "TRUE"

    rows = await conn.fetch(f"""
        SELECT
            p.id, p.name, p.main_position, p.photo_url, p.country_id,
            p.current_market_value_eur,
            DATE_PART('year', AGE(p.date_of_birth)) AS age,
            COALESCE(p.alternate_positions, ARRAY[]::text[]) AS alternate_positions,
            COALESCE(ar.roles, '[]'::jsonb) AS alternate_roles,
            co.name AS country_name, co.flag_url AS country_flag_url,
            p.club_id, cl.name AS club_name, cl.logo_url AS club_logo_url,
            l.id AS league_id, l.name AS league_name, l.logo_url AS league_logo_url, l.country_id AS league_country_id,
            lco.name AS league_country_name, lco.flag_url AS league_country_flag_url,
            p.umap_x, p.umap_y,
            {_stat_select('p')}
        FROM players p
        LEFT JOIN countries co ON p.country_id = co.id
        LEFT JOIN clubs cl ON p.club_id = cl.id
        LEFT JOIN leagues l ON cl.league_id = l.id
        LEFT JOIN countries lco ON l.country_id = lco.id
        LEFT JOIN (
            SELECT player_id, jsonb_agg(row_to_json(pap.*)::jsonb - 'player_id') AS roles
            FROM player_alternate_positions pap
            GROUP BY player_id
        ) ar ON ar.player_id = p.id
        WHERE {where}
        ORDER BY p.name ASC
    """, *args)

    return [PlayerSummary(**_build_player(row)) for row in rows]


@router.get("/{player_id}", response_model=PlayerDetail)
async def get_player(
    player_id: int,
    conn: Connection = Depends(db_conn)
):
    row = await conn.fetchrow(f"""
        SELECT
            p.id, p.name, p.main_position, p.photo_url,
            DATE_PART('year', AGE(p.date_of_birth)) AS age,
            p.date_of_birth, p.preferred_foot, p.height_cm, p.current_market_value_eur,
            p.matches, p.starts, p.rating, {", ".join(f"p.{c}" for c in PLAYER_DATE_COLUMNS)},
            COALESCE(p.alternate_positions, ARRAY[]::text[]) AS alternate_positions,
            COALESCE(ar.roles, '[]'::jsonb) AS alternate_roles,
            p.country_id, co.name AS country_name, co.flag_url AS country_flag_url,
            p.club_id, cl.name AS club_name, cl.logo_url AS club_logo_url,
            l.id AS league_id, l.name AS league_name, l.logo_url AS league_logo_url, l.country_id AS league_country_id,
            lco.name AS league_country_name, lco.flag_url AS league_country_flag_url,
            p.umap_x, p.umap_y,
            {_stat_select('p')}
        FROM players p
        LEFT JOIN countries co ON p.country_id = co.id
        LEFT JOIN clubs cl ON p.club_id = cl.id
        LEFT JOIN leagues l ON cl.league_id = l.id
        LEFT JOIN countries lco ON l.country_id = lco.id
        LEFT JOIN (
            SELECT player_id, jsonb_agg(row_to_json(pap.*)::jsonb - 'player_id') AS roles
            FROM player_alternate_positions pap
            GROUP BY player_id
        ) ar ON ar.player_id = p.id
        WHERE p.id = $1
    """, player_id)

    if not row:
        raise HTTPException(status_code=404, detail="Player not found")

    return PlayerDetail(**_build_player(row, include_detail=True))
