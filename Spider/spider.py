import pandas as pd
import pymysql
import numpy as np
import os

# 数据库连接（参考 UserDao.py）
def get_connection():
    return pymysql.connect(host='localhost', port=3306, user='root', passwd='123456', db='26py_p92573', charset='utf8mb4')

# 城市列表：文件后缀 -> 城市中文名
city_map = {
    'sy': '三亚',
    'nn': '南宁',
    'lz': '柳州',
    'hk': '海口',
    'gz': '广州',
    'sz': '深圳',
}

# 当前脚本目录
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

conn = get_connection()
cursor = conn.cursor()

# 建表（新增 city 字段）
cursor.execute('''
CREATE TABLE IF NOT EXISTS ershoufang_data (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    city        VARCHAR(50),
    district    VARCHAR(255),
    property    VARCHAR(255),
    img         VARCHAR(255),
    address     VARCHAR(255),
    price       INT,
    unitPrice   VARCHAR(50),
    floor       VARCHAR(50),
    totalFloors VARCHAR(50),
    houseType   VARCHAR(50),
    area        VARCHAR(50),
    orientation VARCHAR(50),
    link        VARCHAR(255)
)
''')
conn.commit()

total_inserted = 0

for suffix, city_name in city_map.items():
    csv_file = os.path.join(BASE_DIR, f'processed_ershoufang_data_{suffix}.csv')
    if not os.path.exists(csv_file):
        print(f'文件不存在，跳过：{csv_file}')
        continue

    df = pd.read_csv(csv_file)
    df = df.fillna(value=np.nan)

    # CSV 列名（中文）映射到插入顺序
    # 列顺序：区,房源,图片链接,地址,价格,单价,楼层,总楼层,户型,面积,朝向,详情链接
    count = 0
    for index, row in df.iterrows():
        sql = """
        INSERT INTO ershoufang_data(
            city, district, property, img, address,
            price, unitPrice, floor, totalFloors,
            houseType, area, orientation, link
        ) VALUES (
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s,
            %s, %s, %s, %s
        )
        """
        values = [city_name] + [None if pd.isna(v) else v for v in row]
        cursor.execute(sql, tuple(values))
        count += 1

    conn.commit()
    total_inserted += count
    print(f'{city_name}（{suffix}）：已插入 {count} 条记录')

cursor.close()
conn.close()
print(f'\n全部完成，共插入 {total_inserted} 条记录到 ershoufang_data 表')
