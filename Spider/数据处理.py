import pandas as pd
import re

df = pd.read_csv('ershoufang_data_sy.csv')

# 处理复合数据列，提取楼层数、面积、朝向和户型
def process_composite_data(data):
    data_str = str(data)
    # 分割字符串，使用 ' | ' 作为分隔符
    parts = data_str.split(' | ')
    # 初始化变量
    floor = None
    area = None
    orientation = None
    house_type = None

    # 遍历分割后的列表，提取信息
    for part in parts:
        # 提取楼层数
        if '层' in part:
            floor_match = re.search(r'共(\d+)层', part)
            if floor_match:
                floor = '共' + floor_match.group(1) + '层'
        # 提取面积
        area_match = re.search(r'(\d+\.?\d*)平米', part)
        if area_match:
            area = area_match.group(1) + '平米'
        # 提取朝向
        orientation_match = re.search(r'([东南西北]+)', part)
        if orientation_match:
            orientation = orientation_match.group(1)
        # 提取户型
        house_type_match = re.search(r'(\d+室\d*厅?)', part)
        if house_type_match:
            house_type = house_type_match.group(1)

    return floor, area, orientation, house_type

# 应用函数
df[['总楼层', '面积', '朝向', '户型']] = df['总楼层'].apply(lambda x: pd.Series(process_composite_data(x)))

# 打印处理后的数据以供检查
print(df[['总楼层', '面积', '朝向', '户型']])

# 将处理后的数据保存到新的CSV文件
output_file = 'processed_ershoufang_data_sy.csv'
df.to_csv(output_file, index=False, encoding='utf-8-sig')

print(f"数据已保存到 {output_file}")