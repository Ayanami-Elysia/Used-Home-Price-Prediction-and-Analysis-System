import json
from Dao.HouseDao import get_connection, SearchHouseDao, GetHouseByIdDao


def _house_row_dict(r):
    if not r:
        return None
    return {
        'id': r[0], 'city': r[1], 'district': r[2], 'property': r[3],
        'img': r[4], 'address': r[5], 'price': r[6], 'unitPrice': r[7],
        'floor': r[8], 'totalFloors': r[9], 'houseType': r[10],
        'area': r[11], 'orientation': r[12], 'link': r[13]
    }


# ─── 偏好 ───
def get_user_preference_dao(user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT user_id, preferred_city, preferred_district, price_min_wan, price_max_wan, house_type_pref
           FROM py_user_preference WHERE user_id=%s""",
        (user_id,)
    )
    row = cur.fetchone()
    cur.close()
    conn.close()
    if not row:
        return None
    return {
        'user_id': row[0],
        'preferred_city': row[1],
        'preferred_district': row[2],
        'price_min_wan': float(row[3]) if row[3] is not None else None,
        'price_max_wan': float(row[4]) if row[4] is not None else None,
        'house_type_pref': row[5],
    }


def upsert_user_preference_dao(user_id, city=None, district=None, price_min=None, price_max=None, house_type=None):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO py_user_preference
           (user_id, preferred_city, preferred_district, price_min_wan, price_max_wan, house_type_pref)
           VALUES (%s,%s,%s,%s,%s,%s)
           ON DUPLICATE KEY UPDATE
             preferred_city=VALUES(preferred_city),
             preferred_district=VALUES(preferred_district),
             price_min_wan=VALUES(price_min_wan),
             price_max_wan=VALUES(price_max_wan),
             house_type_pref=VALUES(house_type_pref)""",
        (user_id, city, district, price_min, price_max, house_type)
    )
    conn.commit()
    cur.close()
    conn.close()
    return True


# ─── 行为 ───
def log_behavior_dao(user_id, action_type, house_id=None, action_detail=None):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO py_user_behavior (user_id, house_id, action_type, action_detail)
           VALUES (%s,%s,%s,%s)""",
        (user_id, house_id, action_type, action_detail)
    )
    conn.commit()
    cur.close()
    conn.close()
    return True


def recent_behavior_districts_dao(user_id, limit=5):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT action_detail FROM py_user_behavior
           WHERE user_id=%s AND action_type='search' AND action_detail IS NOT NULL AND action_detail != ''
           ORDER BY created_at DESC LIMIT %s""",
        (user_id, int(limit))
    )
    rows = [x[0] for x in cur.fetchall()]
    cur.close()
    conn.close()
    return rows


# ─── 房价历史（时限） ───
def house_price_history_dao(house_id, date_from=None, date_to=None):
    conn = get_connection()
    cur = conn.cursor()
    sql = """SELECT id, house_id, price, record_date FROM house_price_history WHERE house_id=%s"""
    params = [house_id]
    if date_from:
        sql += " AND record_date >= %s"
        params.append(date_from)
    if date_to:
        sql += " AND record_date <= %s"
        params.append(date_to)
    sql += " ORDER BY record_date ASC"
    cur.execute(sql, params)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [{'id': r[0], 'house_id': r[1], 'price': r[2], 'record_date': str(r[3])} for r in rows]


# ─── 配套 ───
def house_facilities_dao(house_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT id, facility_type, name, distance_m FROM house_facility
           WHERE house_id=%s ORDER BY distance_m ASC""",
        (house_id,)
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [{'id': r[0], 'type': r[1], 'name': r[2], 'distance_m': r[3]} for r in rows]


# ─── 收藏 ───
def list_favorites_dao(user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT house_id FROM py_favorite WHERE user_id=%s ORDER BY created_at DESC""",
        (user_id,)
    )
    ids = [r[0] for r in cur.fetchall()]
    cur.close()
    conn.close()
    out = []
    for hid in ids:
        r = GetHouseByIdDao(hid)
        if r:
            out.append(_house_row_dict(r))
    return out


def add_favorite_dao(user_id, house_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT IGNORE INTO py_favorite (user_id, house_id) VALUES (%s,%s)""",
        (user_id, house_id)
    )
    conn.commit()
    cur.close()
    conn.close()
    return True


def remove_favorite_dao(user_id, house_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM py_favorite WHERE user_id=%s AND house_id=%s", (user_id, house_id))
    conn.commit()
    cur.close()
    conn.close()
    return True


# ─── 对比（最多 4 套） ───
def list_compare_dao(user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT house_id FROM py_compare WHERE user_id=%s ORDER BY sort_order ASC, id ASC""",
        (user_id,)
    )
    ids = [r[0] for r in cur.fetchall()]
    cur.close()
    conn.close()
    out = []
    for hid in ids:
        r = GetHouseByIdDao(hid)
        if r:
            out.append(_house_row_dict(r))
    return out


def add_compare_dao(user_id, house_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM py_compare WHERE user_id=%s", (user_id,))
    if cur.fetchone()[0] >= 4:
        cur.close()
        conn.close()
        return False, '最多对比 4 套房源'
    cur.execute(
        """INSERT INTO py_compare (user_id, house_id, sort_order)
           VALUES (%s,%s,0) ON DUPLICATE KEY UPDATE house_id=house_id""",
        (user_id, house_id)
    )
    conn.commit()
    cur.close()
    conn.close()
    return True, None


def clear_compare_dao(user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM py_compare WHERE user_id=%s", (user_id,))
    conn.commit()
    cur.close()
    conn.close()
    return True


# ─── 反馈 ───
def add_feedback_dao(user_id, house_id, rating, comment, source_type='recommend'):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO py_feedback (user_id, house_id, rating, comment, source_type)
           VALUES (%s,%s,%s,%s,%s)""",
        (user_id, house_id, rating, comment, source_type)
    )
    conn.commit()
    cur.close()
    conn.close()
    return True


def list_feedback_by_user_dao(user_id, limit=50):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT id, house_id, rating, comment, source_type, created_at
           FROM py_feedback WHERE user_id=%s ORDER BY created_at DESC LIMIT %s""",
        (user_id, int(limit))
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [
        {
            'id': r[0], 'house_id': r[1], 'rating': r[2], 'comment': r[3],
            'source_type': r[4], 'created_at': str(r[5])
        }
        for r in rows
    ]


# ─── 推荐（偏好 + 最近搜索区域 + 行为房源所在区） ───
def recommend_for_user_dao(user_id, limit=8):
    pref = get_user_preference_dao(user_id)
    city = pref['preferred_city'] if pref and pref.get('preferred_city') else ''
    district_kw = pref['preferred_district'] if pref and pref.get('preferred_district') else ''
    if not district_kw:
        for d in recent_behavior_districts_dao(user_id, 5):
            if d:
                district_kw = d
                break
    pmin = int(pref['price_min_wan']) if pref and pref.get('price_min_wan') is not None else None
    pmax = int(pref['price_max_wan']) if pref and pref.get('price_max_wan') is not None else None
    ht = pref['house_type_pref'] if pref and pref.get('house_type_pref') else ''
    res = SearchHouseDao(
        city=city or None,
        district=district_kw or None,
        price_min=pmin,
        price_max=pmax,
        house_type=ht or None,
        page=1,
        limit=limit
    )
    rows = [_house_row_dict(r) for r in res['data']]
    if len(rows) < limit:
        extra = SearchHouseDao(city=None, district=None, price_min=None, price_max=None,
                               house_type=None, page=1, limit=limit - len(rows))
        seen = {x['id'] for x in rows if x}
        for r in extra['data']:
            h = _house_row_dict(r)
            if h and h['id'] not in seen:
                rows.append(h)
                seen.add(h['id'])
            if len(rows) >= limit:
                break
    return rows[:limit]


# ─── 分析师：报告 ───
def analyst_list_reports_dao():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT id, analyst_id, title, summary, content_json, is_shared, created_at
           FROM analyst_report ORDER BY created_at DESC LIMIT 100"""
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    out = []
    for r in rows:
        cj = r[4]
        if isinstance(cj, (bytes, str)):
            try:
                cj = json.loads(cj) if isinstance(cj, str) else json.loads(cj.decode('utf-8'))
            except Exception:
                cj = {}
        out.append({
            'id': r[0], 'analyst_id': r[1], 'title': r[2], 'summary': r[3],
            'content_json': cj, 'is_shared': bool(r[5]), 'created_at': str(r[6])
        })
    return out


def analyst_create_report_dao(analyst_id, title, summary, content_obj):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO analyst_report (analyst_id, title, summary, content_json, is_shared)
           VALUES (%s,%s,%s,%s,0)""",
        (analyst_id, title, summary, json.dumps(content_obj, ensure_ascii=False))
    )
    conn.commit()
    rid = cur.lastrowid
    cur.close()
    conn.close()
    return rid


def analyst_set_report_shared_dao(report_id, shared):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE analyst_report SET is_shared=%s WHERE id=%s", (1 if shared else 0, report_id))
    conn.commit()
    cur.close()
    conn.close()
    return True


# ─── 分析师：模型 ───
def analyst_list_models_dao():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT id, name, version, metrics_json, status, updated_at FROM analyst_model ORDER BY updated_at DESC"""
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    out = []
    for r in rows:
        mj = r[3]
        if isinstance(mj, (bytes, str)):
            try:
                mj = json.loads(mj) if isinstance(mj, str) else json.loads(mj.decode('utf-8'))
            except Exception:
                mj = {}
        out.append({
            'id': r[0], 'name': r[1], 'version': r[2], 'metrics_json': mj,
            'status': r[4], 'updated_at': str(r[5])
        })
    return out


def analyst_upsert_model_dao(name, version, metrics_obj, status):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM analyst_model WHERE name=%s AND version=%s", (name, version))
    ex = cur.fetchone()
    if ex:
        cur.execute(
            """UPDATE analyst_model SET metrics_json=%s, status=%s WHERE id=%s""",
            (json.dumps(metrics_obj, ensure_ascii=False), status, ex[0])
        )
    else:
        cur.execute(
            """INSERT INTO analyst_model (name, version, metrics_json, status) VALUES (%s,%s,%s,%s)""",
            (name, version, json.dumps(metrics_obj, ensure_ascii=False), status)
        )
    conn.commit()
    cur.close()
    conn.close()
    return True


# ─── 分析师：异常 ───
def analyst_list_anomalies_dao(only_open=True):
    conn = get_connection()
    cur = conn.cursor()
    sql = """SELECT id, city, district, anomaly_type, detail_json, severity, detected_at, acknowledged
             FROM analyst_anomaly"""
    if only_open:
        sql += " WHERE acknowledged=0"
    sql += " ORDER BY severity DESC, detected_at DESC LIMIT 200"
    cur.execute(sql)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    out = []
    for r in rows:
        dj = r[4]
        if isinstance(dj, (bytes, str)):
            try:
                dj = json.loads(dj) if isinstance(dj, str) else json.loads(dj.decode('utf-8'))
            except Exception:
                dj = {}
        out.append({
            'id': r[0], 'city': r[1], 'district': r[2], 'anomaly_type': r[3],
            'detail_json': dj, 'severity': r[5], 'detected_at': str(r[6]) if r[6] else None,
            'acknowledged': bool(r[7])
        })
    return out


def analyst_ack_anomaly_dao(aid):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE analyst_anomaly SET acknowledged=1 WHERE id=%s", (aid,))
    conn.commit()
    cur.close()
    conn.close()
    return True


def analyst_mining_summary_dao():
    """多维度聚合摘要（数据分析与挖掘）"""
    from Dao.HouseDao import DashboardStatsDao, AnalysisDistrictDao
    dash = DashboardStatsDao()
    dist = AnalysisDistrictDao(None)
    return {
        'global': {
            'total': dash['summary'][0],
            'avg_price': float(dash['summary'][1]) if dash['summary'][1] else 0,
        },
        'top_regions': [{'name': r[0], 'count': r[1]} for r in dist[:12]],
    }
