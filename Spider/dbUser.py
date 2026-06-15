from pymysql import connect, cursors

# 使用字典游标
conn = connect(
    host='localhost',
    port=3306,
    user='root',
    password='123456',
    database='ershoufang_sz',
    charset='utf8mb4',
    cursorclass=cursors.DictCursor  # 返回字典格式的结果
)

cursor = conn.cursor()

def querys(sql, params, type='no_select'):
    params = tuple(params)
    cursor.execute(sql, params)  # 执行SQL语句
    if type != 'no_select':
        data_list = cursor.fetchall()  # 获取查询结果
        conn.commit()
        return data_list
    else:
        conn.commit()
        return '数据库语句执行成功'

def getAllUser():
    userList = querys('select * from user', [], 'select')
    return userList
# print(getAllUser())
