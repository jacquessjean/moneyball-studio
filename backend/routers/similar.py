from fastapi import APIRouter, HTTPException, Depends, Query
from typing import AsyncGenerator
from asyncpg import Connection
from database import get_db_connection
from models import PlayerSummary, Club, League, Country, SimilarPlayer
from roles import broad_role, specific_role, clean_position

router = APIRouter()

async def db_conn() -> AsyncGenerator[Connection, None]:
    async for conn in get_db_connection():
        yield conn

@router.get("/{player_id}/similar", response_model=list[SimilarPlayer])
async def get_similar_players(
    player_id: int,
    limit: int = Query(20, ge=1, le=100),
    conn: Connection = Depends(db_conn)
):
    target = await conn.fetchrow("""
        SELECT p.id, p.main_position, p.stats_vector,
            COALESCE(ap.roles, ARRAY[]::text[]) AS alternate_roles
        FROM players p
        LEFT JOIN (
            SELECT player_id, ARRAY_AGG(DISTINCT role) AS roles
            FROM player_alternate_positions GROUP BY player_id
        ) ap ON ap.player_id = p.id
        WHERE p.id = $1 AND p.stats_vector IS NOT NULL
    """, player_id)

    if not target:
        raise HTTPException(status_code=404, detail="Player not found or no stats.")

    vector = target['stats_vector']
    # Collect all roles the target fills — a candidate qualifies if it shares any.
    target_roles = []
    if target['main_position']:
        role = specific_role(target['main_position'])
        if role:
            target_roles.append(role)
    for r in (target['alternate_roles'] or []):
        if r and r not in target_roles:
            target_roles.append(r)

    if not target_roles:
        raise HTTPException(status_code=404, detail="Target player has no mappable roles.")

    rows = await conn.fetch("""
        SELECT p.id, p.name, p.main_position, p.photo_url,
            p.current_market_value_eur,
            DATE_PART('year', AGE(p.date_of_birth))::int AS age,
            co.id AS country_id, co.name AS country_name, co.flag_url AS country_flag_url,
            cl.id AS club_id, cl.name AS club_name, cl.logo_url AS club_logo_url,
            l.id AS league_id, l.name AS league_name, l.logo_url AS league_logo_url,
            lco.id AS league_country_id, lco.name AS league_country_name, lco.flag_url AS league_country_flag_url,
            1 - (p.stats_vector <=> $1::vector) AS similarity_score
        FROM players p
        LEFT JOIN countries co ON p.country_id = co.id
        LEFT JOIN clubs cl ON p.club_id = cl.id
        LEFT JOIN leagues l ON cl.league_id = l.id
        LEFT JOIN countries lco ON l.country_id = lco.id
        WHERE p.id != $2 AND p.stats_vector IS NOT NULL
            AND (
                EXISTS (
                    SELECT 1 FROM player_alternate_positions pap
                    WHERE pap.player_id = p.id AND pap.role = ANY($3::text[])
                )
                OR EXISTS (
                    SELECT 1 FROM unnest($3::text[]) AS tr(role)
                    WHERE tr.role = CASE
                        WHEN UPPER(p.main_position) = 'ST' THEN 'Striker'
                        WHEN UPPER(p.main_position) IN ('LW','RW','LM','RM','AM','CAM') THEN 'Creative Attacker'
                        WHEN UPPER(p.main_position) IN ('CM','DM','CDM') THEN 'Midfielder'
                        WHEN UPPER(p.main_position) IN ('LB','RB','LWB','RWB') THEN 'Fullback'
                        WHEN UPPER(p.main_position) = 'CB' THEN 'Center Back'
                        ELSE NULL
                    END
                )
            )
        ORDER BY p.stats_vector <=> $1::vector ASC
        LIMIT $4
    """, vector, player_id, target_roles, limit)

    return [
        SimilarPlayer(
            player=PlayerSummary(
                id=row['id'],
                name=row['name'],
                category=broad_role(row['main_position']),
                main_position=clean_position(row['main_position']),
                age=row['age'],
                photo_url=row['photo_url'],
                current_market_value_eur=row['current_market_value_eur'],
                country=Country(id=row['country_id'], name=row['country_name'], flag_url=row['country_flag_url']) if row['country_name'] else None,
                club=Club(
                    id=row['club_id'],
                    name=row['club_name'],
                    logo_url=row['club_logo_url'],
                    league=League(
                        id=row['league_id'],
                        name=row['league_name'],
                        logo_url=row['league_logo_url'],
                        country=Country(
                            id=row['league_country_id'],
                            name=row['league_country_name'],
                            flag_url=row['league_country_flag_url']
                        ) if row['league_country_name'] else None
                    ) if row['league_name'] else None
                ) if row['club_name'] else None
            ),
            similarity_score=round(row['similarity_score'], 4)
        )
        for row in rows
    ]
