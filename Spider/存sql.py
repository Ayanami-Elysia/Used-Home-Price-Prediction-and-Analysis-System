import pandas as pd
import pymysql
import numpy as np  # 导入numpy库以处理NaN

# 数据库连接配置
db_host = 'localhost'
db_user = 'root'
db_password = '123456'
db_name = '26py_p92573'

# 连接到MySQL数据库
conn = pymysql.connect(host=db_host, user=db_user, password=db_password, database=db_name, charset='utf8mb4')
cursor = conn.cursor()

# 读取已处理的CSV文件
df = pd.read_csv('processed_ershoufang_data_sy.csv')

# 将NaN值替换为numpy的NaN
df = df.fillna(value=np.nan)

# 创建数据库表
cursor.execute('''
CREATE TABLE IF NOT EXISTS ershoufang_data_sy (
    id INT AUTO_INCREMENT PRIMARY KEY,
    district VARCHAR(255),
    property VARCHAR(255),
    img VARCHAR(255),
    address VARCHAR(255),
    price INT,
    unitPrice VARCHAR(50),
    floor VARCHAR(50),
    totalFloors VARCHAR(50),
    houseType VARCHAR(50),
    area VARCHAR(50),
    orientation VARCHAR(50),
    link VARCHAR(255)
)
''')

# 插入数据
for index, row in df.iterrows():
    sql = """
    INSERT INTO ershoufang_data_sy(
        district, property, img, address, price, unitPrice, floor, totalFloors, houseType, area, orientation, link
    ) VALUES (
        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
    )
    """
    # 将numpy的NaN转换为None，以便pymysql可以正确处理
    row = [None if pd.isna(value) else value for value in row]
    cursor.execute(sql, tuple(row))

# 提交事务
conn.commit()

# 关闭数据库连接
cursor.close()
conn.close()

print("数据已保存到数据库")