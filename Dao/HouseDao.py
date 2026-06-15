import pymysql


# 数据库连接
def get_connection():
    return pymysql.connect(host='localhost', port=3306, user='root', passwd='123456', db='26py_p92573', charset='utf8mb4')


# ──────────────────────────────────────────────
# 查询列表（分页 + 搜索）
# ──────────────────────────────────────────────
def ListHouseDao(city=None, district=None, page=1, limit=20):
    conn = get_connection()
    cursor = conn.cursor()
    offset = (page - 1) * limit

    where = "WHERE 1=1"
    params = []
    if city:
        where += " AND city LIKE %s"
        params.append(f"%{city}%")
    if district:
        where += " AND district LIKE %s"
        params.append(f"%{district}%")

    count_sql = f"SELECT COUNT(*) FROM ershoufang_data {where}"
    cursor.execute(count_sql, params)
    total = cursor.fetchone()[0]

    data_sql = f"SELECT * FROM ershoufang_data {where} LIMIT %s, %s"
    cursor.execute(data_sql, params + [offset, limit])
    data = cursor.fetchall()

    cursor.close()
    conn.close()
    return {"total": total, "data": data}


# ──────────────────────────────────────────────
# 根据ID查询单条
# ──────────────────────────────────────────────
def GetHouseByIdDao(house_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM ershoufang_data WHERE id = %s", (house_id,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    return row


# ──────────────────────────────────────────────
# 新增
# ──────────────────────────────────────────────
def AddHouseDao(city, district, property_, img, address, price, unitPrice, floor, totalFloors, houseType, area, orientation, link):
    conn = get_connection()
    cursor = conn.cursor()
    sql = """
        INSERT INTO ershoufang_data
            (city, district, property, img, address, price, unitPrice, floor, totalFloors, houseType, area, orientation, link)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """
    cursor.execute(sql, (city, district, property_, img, address, price, unitPrice, floor, totalFloors, houseType, area, orientation, link))
    conn.commit()
    cursor.close()
    conn.close()
    return True


# ──────────────────────────────────────────────
# 修改
# ──────────────────────────────────────────────
def UpdateHouseDao(house_id, city, district, property_, img, address, price, unitPrice, floor, totalFloors, houseType, area, orientation, link):
    conn = get_connection()
    cursor = conn.cursor()
    sql = """
        UPDATE ershoufang_data SET
            city=%s, district=%s, property=%s, img=%s, address=%s,
            price=%s, unitPrice=%s, floor=%s, totalFloors=%s,
            houseType=%s, area=%s, orientation=%s, link=%s
        WHERE id=%s
    """
    cursor.execute(sql, (city, district, property_, img, address, price, unitPrice, floor, totalFloors, houseType, area, orientation, link, house_id))
    conn.commit()
    cursor.close()
    conn.close()
    return True


# ──────────────────────────────────────────────
# 删除
# ──────────────────────────────────────────────
def DeleteHouseDao(house_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM ershoufang_data WHERE id = %s", (house_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return True


# ──────────────────────────────────────────────
# 分析：各城市各区二手房数量
# ──────────────────────────────────────────────
def AnalysisDistrictDao(city=None):
    conn = get_connection()
    cursor = conn.cursor()
    if city:
        sql = "SELECT district, COUNT(*) AS cnt FROM ershoufang_data WHERE city=%s GROUP BY district ORDER BY cnt DESC LIMIT 20"
        cursor.execute(sql, (city,))
    else:
        sql = "SELECT city, COUNT(*) AS cnt FROM ershoufang_data GROUP BY city ORDER BY cnt DESC"
        cursor.execute(sql)
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return data


# ──────────────────────────────────────────────
# 分析：不同楼层的平均价格
# ──────────────────────────────────────────────
def AnalysisFloorPriceDao(city=None):
    conn = get_connection()
    cursor = conn.cursor()
    where = "WHERE floor IS NOT NULL AND floor != '' AND price IS NOT NULL"
    params = []
    if city:
        where += " AND city = %s"
        params.append(city)
    sql = f"""
        SELECT floor, ROUND(AVG(price), 2) AS avg_price
        FROM ershoufang_data
        {where}
        GROUP BY floor
        ORDER BY avg_price DESC
    """
    cursor.execute(sql, params)
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return data


# ──────────────────────────────────────────────
# 分析：不同朝向的房屋数量
# ──────────────────────────────────────────────
def AnalysisOrientationDao(city=None):
    conn = get_connection()
    cursor = conn.cursor()
    where = "WHERE orientation IS NOT NULL AND orientation != ''"
    params = []
    if city:
        where += " AND city = %s"
        params.append(city)
    sql = f"""
        SELECT orientation, COUNT(*) AS cnt
        FROM ershoufang_data
        {where}
        GROUP BY orientation
        ORDER BY cnt DESC
        LIMIT 15
    """
    cursor.execute(sql, params)
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return data


# ──────────────────────────────────────────────
# 分析：面积分布（按区间统计）
# ──────────────────────────────────────────────
def AnalysisAreaDao(city=None):
    conn = get_connection()
    cursor = conn.cursor()
    where = "WHERE area IS NOT NULL AND area != ''"
    params = []
    if city:
        where += " AND city = %s"
        params.append(city)
    sql = f"""
        SELECT
            CASE
                WHEN CAST(REPLACE(area,'平米','') AS DECIMAL(10,2)) < 50  THEN '50㎡以下'
                WHEN CAST(REPLACE(area,'平米','') AS DECIMAL(10,2)) < 80  THEN '50-80㎡'
                WHEN CAST(REPLACE(area,'平米','') AS DECIMAL(10,2)) < 100 THEN '80-100㎡'
                WHEN CAST(REPLACE(area,'平米','') AS DECIMAL(10,2)) < 120 THEN '100-120㎡'
                WHEN CAST(REPLACE(area,'平米','') AS DECIMAL(10,2)) < 150 THEN '120-150㎡'
                ELSE '150㎡以上'
            END AS area_range,
            COUNT(*) AS cnt
        FROM ershoufang_data
        {where}
        GROUP BY area_range
        ORDER BY cnt DESC
    """
    cursor.execute(sql, params)
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return data


# ──────────────────────────────────────────────
# 首页搜索（城市/区域/价格区间/户型）
# ──────────────────────────────────────────────
def SearchHouseDao(city=None, district=None, price_min=None, price_max=None,
                   house_type=None, page=1, limit=12):
    conn = get_connection()
    cursor = conn.cursor()
    offset = (page - 1) * limit
    where = "WHERE 1=1"
    params = []
    if city:
        where += " AND city = %s"; params.append(city)
    if district:
        where += " AND district LIKE %s"; params.append(f"%{district}%")
    if price_min is not None:
        where += " AND price >= %s"; params.append(price_min)
    if price_max is not None:
        where += " AND price <= %s"; params.append(price_max)
    if house_type:
        where += " AND houseType LIKE %s"; params.append(f"%{house_type}%")
    cursor.execute(f"SELECT COUNT(*) FROM ershoufang_data {where}", params)
    total = cursor.fetchone()[0]
    cursor.execute(f"SELECT * FROM ershoufang_data {where} LIMIT %s, %s",
                   params + [offset, limit])
    data = cursor.fetchall()
    cursor.close(); conn.close()
    return {'total': total, 'data': data}


# ──────────────────────────────────────────────
# 小区分析：某城市各小区房源数量 Top N
# ──────────────────────────────────────────────
def AnalysisPropertyDao(city=None, limit=50):
    conn = get_connection()
    cursor = conn.cursor()
    where = "WHERE property IS NOT NULL AND property != ''"
    params = []
    if city:
        where += " AND city = %s"
        params.append(city)
    sql = f"""
        SELECT property, COUNT(*) AS cnt, ROUND(AVG(price),2) AS avg_price
        FROM ershoufang_data
        {where}
        GROUP BY property
        ORDER BY cnt DESC
        LIMIT {int(limit)}
    """
    cursor.execute(sql, params)
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return data


# ──────────────────────────────────────────────
# 小区分析：某小区的详细统计
# ──────────────────────────────────────────────
def PropertyDetailDao(property_name, city=None):
    conn = get_connection()
    cursor = conn.cursor()
    where = "WHERE property = %s"
    params = [property_name]
    if city:
        where += " AND city = %s"
        params.append(city)
    # 均价、最高、最低、数量
    cursor.execute(f"""
        SELECT COUNT(*) AS cnt,
               ROUND(AVG(price),2), MAX(price), MIN(price),
               ROUND(AVG(CAST(REPLACE(area,'平米','') AS DECIMAL(10,2))),2)
        FROM ershoufang_data {where}
    """, params)
    summary = cursor.fetchone()
    # 户型分布
    cursor.execute(f"""
        SELECT houseType, COUNT(*) AS cnt
        FROM ershoufang_data {where}
        WHERE houseType IS NOT NULL AND houseType != ''
        GROUP BY houseType ORDER BY cnt DESC LIMIT 10
    """, params)
    htypes = cursor.fetchall()
    # 楼层分布
    cursor.execute(f"""
        SELECT floor, COUNT(*) AS cnt
        FROM ershoufang_data {where}
        WHERE floor IS NOT NULL AND floor != ''
        GROUP BY floor ORDER BY cnt DESC
    """, params)
    floors = cursor.fetchall()
    cursor.close()
    conn.close()
    return {'summary': summary, 'htypes': htypes, 'floors': floors}
def GetCityListDao():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT city FROM ershoufang_data ORDER BY city")
    data = [row[0] for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return data


# ──────────────────────────────────────────────
# 仪表盘：各城市概况统计
# ──────────────────────────────────────────────
def DashboardStatsDao():
    conn = get_connection()
    cursor = conn.cursor()
    # 总数、均价、最高价、最低价
    cursor.execute("""
        SELECT COUNT(*) AS total,
               ROUND(AVG(price),2) AS avg_price,
               MAX(price) AS max_price,
               MIN(price) AS min_price
        FROM ershoufang_data WHERE price IS NOT NULL
    """)
    summary = cursor.fetchone()
    # 各城市房源数 + 均价
    cursor.execute("""
        SELECT city, COUNT(*) AS cnt, ROUND(AVG(price),2) AS avg_price
        FROM ershoufang_data
        WHERE price IS NOT NULL
        GROUP BY city ORDER BY cnt DESC
    """)
    city_stats = cursor.fetchall()
    cursor.close()
    conn.close()
    return {'summary': summary, 'city_stats': city_stats}


# ──────────────────────────────────────────────
# 价格因素：户型 vs 均价
# ──────────────────────────────────────────────
def PriceByHouseTypeDao(city=None):
    conn = get_connection()
    cursor = conn.cursor()
    where = "WHERE price IS NOT NULL AND houseType IS NOT NULL AND houseType != ''"
    params = []
    if city:
        where += " AND city = %s"
        params.append(city)
    sql = f"""
        SELECT houseType, ROUND(AVG(price),2) AS avg_price, COUNT(*) AS cnt
        FROM ershoufang_data {where}
        GROUP BY houseType ORDER BY avg_price DESC LIMIT 15
    """
    cursor.execute(sql, params)
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return data


# ──────────────────────────────────────────────
# 价格因素：面积段 vs 均价
# ──────────────────────────────────────────────
def PriceByAreaDao(city=None):
    conn = get_connection()
    cursor = conn.cursor()
    where = "WHERE price IS NOT NULL AND area IS NOT NULL AND area != ''"
    params = []
    if city:
        where += " AND city = %s"
        params.append(city)
    sql = f"""
        SELECT
            CASE
                WHEN CAST(REPLACE(area,'平米','') AS DECIMAL(10,2)) < 50  THEN '50㎡以下'
                WHEN CAST(REPLACE(area,'平米','') AS DECIMAL(10,2)) < 80  THEN '50-80㎡'
                WHEN CAST(REPLACE(area,'平米','') AS DECIMAL(10,2)) < 100 THEN '80-100㎡'
                WHEN CAST(REPLACE(area,'平米','') AS DECIMAL(10,2)) < 120 THEN '100-120㎡'
                WHEN CAST(REPLACE(area,'平米','') AS DECIMAL(10,2)) < 150 THEN '120-150㎡'
                ELSE '150㎡以上'
            END AS area_range,
            ROUND(AVG(price),2) AS avg_price,
            COUNT(*) AS cnt
        FROM ershoufang_data {where}
        GROUP BY area_range ORDER BY avg_price ASC
    """
    cursor.execute(sql, params)
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return data


# ──────────────────────────────────────────────
# 价格因素：朝向 vs 均价
# ──────────────────────────────────────────────
def PriceByOrientationDao(city=None):
    conn = get_connection()
    cursor = conn.cursor()
    where = "WHERE price IS NOT NULL AND orientation IS NOT NULL AND orientation != ''"
    params = []
    if city:
        where += " AND city = %s"
        params.append(city)
    sql = f"""
        SELECT orientation, ROUND(AVG(price),2) AS avg_price, COUNT(*) AS cnt
        FROM ershoufang_data {where}
        GROUP BY orientation ORDER BY avg_price DESC LIMIT 12
    """
    cursor.execute(sql, params)
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return data


# ──────────────────────────────────────────────
# 价格因素：城市 vs 均价（用于对比）
# ──────────────────────────────────────────────
def PriceByCityDao():
    conn = get_connection()
    cursor = conn.cursor()
    sql = """
        SELECT city,
               ROUND(AVG(price),2) AS avg_price,
               ROUND(MIN(price),2) AS min_price,
               ROUND(MAX(price),2) AS max_price
        FROM ershoufang_data
        WHERE price IS NOT NULL
        GROUP BY city ORDER BY avg_price DESC
    """
    cursor.execute(sql)
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return data


# ──────────────────────────────────────────────
# 价格因素：总楼层数 vs 均价
# totalFloors 格式为 '共X层'，用 SUBSTRING_INDEX + TRIM 提取数字
# ──────────────────────────────────────────────
def PriceByTotalFloorsDao(city=None):
    conn = get_connection()
    cursor = conn.cursor()
    where = "WHERE price IS NOT NULL AND totalFloors IS NOT NULL AND totalFloors != '' AND totalFloors LIKE '共%%层'"
    params = []
    if city:
        where += " AND city = %s"
        params.append(city)
    sql = f"""
        SELECT
            CASE
                WHEN CAST(TRIM(SUBSTRING_INDEX(SUBSTRING_INDEX(totalFloors,'共',-1),'层',1)) AS UNSIGNED) <= 6  THEN '低层(≤6层)'
                WHEN CAST(TRIM(SUBSTRING_INDEX(SUBSTRING_INDEX(totalFloors,'共',-1),'层',1)) AS UNSIGNED) <= 11 THEN '多层(7-11层)'
                WHEN CAST(TRIM(SUBSTRING_INDEX(SUBSTRING_INDEX(totalFloors,'共',-1),'层',1)) AS UNSIGNED) <= 18 THEN '小高层(12-18层)'
                WHEN CAST(TRIM(SUBSTRING_INDEX(SUBSTRING_INDEX(totalFloors,'共',-1),'层',1)) AS UNSIGNED) <= 33 THEN '高层(19-33层)'
                ELSE '超高层(>33层)'
            END AS floor_type,
            ROUND(AVG(price),2) AS avg_price,
            COUNT(*) AS cnt
        FROM ershoufang_data {where}
        GROUP BY floor_type ORDER BY avg_price DESC
    """
    cursor.execute(sql, params)
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return data
