from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
import time
import csv

# 设置ChromeDriver路径
chrome_driver_path = 'chromedriver.exe'  # 根据你的实际路径调整

# 创建浏览器选项
options = webdriver.ChromeOptions()
options.add_argument('--disable-gpu')
options.add_argument('--no-sandbox')
options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0")

# 启动浏览器
service = Service(chrome_driver_path)
driver = webdriver.Chrome(service=service, options=options)

# 打开登录页面，等待手动登录
driver.get('https://sz.ke.com/ershoufang/')
print("请手动登录，然后按Enter键继续...")
input()  # 等待用户手动登录并按下Enter键


# 定义区域简写和全拼的映射字典
districts = {
    'luohuqu': '罗湖区',
    'futianqu': '福田区',
    'nanshanqu': '南山区',
    'yantianqu': '盐田区',
    'baoanqu': '宝安区',
    'longgangqu': '龙岗区',
    'longhuaqu': '龙华区',
    'guangmingqu': '光明区',
    'pingshanqu': '坪山区',
    'dapengxinqu': '大鹏新区'
}


# 每个区爬取的页数
pages_to_scrape = 35

# 定义 CSV 文件的列名
csv_columns = ['区', '房源', '图片链接', '地址', '价格', '单价', '楼层', '总楼层', '户型', '面积', '朝向', '详情链接']

# 创建一个列表来存储所有爬取的数据
data = []

for district, district_name in districts.items():
    print(f"正在爬取 {district_name} 的数据...")
    for page in range(1, pages_to_scrape + 1):
        url = f'https://sz.ke.com/ershoufang/{district}/pg{page}/'
        driver.get(url)

        # 等待页面加载完成
        time.sleep(5)  # 适当调整等待时间

        # 获取房源信息
        room_elements = driver.find_elements(By.XPATH,
                                             '//*[@id="beike"]/div[1]/div[4]/div[1]/div[4]/ul/li/div/div[1]/a')
        # 获取图片链接，明确指定为第一个img
        image_elements = driver.find_elements(By.XPATH,
                                              '//*[@id="beike"]/div[1]/div[4]/div[1]/div[4]/ul/li/a/img[1]')
        # 获取地址信息
        address_elements = driver.find_elements(By.XPATH,
                                                '//*[@id="beike"]/div[1]/div[4]/div[1]/div[4]/ul/li/div/div[2]/div[1]/div/a')
        # 获取价格信息
        price_elements = driver.find_elements(By.XPATH,
                                              '//*[@id="beike"]/div[1]/div[4]/div[1]/div[4]/ul/li/div/div[2]/div[5]/div[1]/span')

        # 获取单价信息（例如：8,138元/平）
        mean_elements = driver.find_elements(By.XPATH,
                                             '//*[@id="beike"]/div[1]/div[4]/div[1]/div[4]/ul/li/div/div[2]/div[5]/div[2]/span')

        # 获取包含楼层、户型、面积和朝向信息的元素
        details_elements = driver.find_elements(By.XPATH,
                                                '//*[@id="beike"]/div[1]/div[4]/div[1]/div[4]/ul/li/div/div[2]/div[2]')

        # 解析并保存信息
        for detail, room, image, address, price, mean in zip(details_elements, room_elements, image_elements, address_elements, price_elements, mean_elements):
            # 解析楼层、户型、面积和朝向信息
            detail_text = detail.text.strip()
            floor_parts = detail_text.split('(')
            if len(floor_parts) > 1:
                floor_text = floor_parts[0].strip()
                total_floors = floor_parts[1].replace(')', '').strip()
            else:
                floor_text = detail_text
                total_floors = ""

            other_info = floor_parts[-1].strip().split('|')
            if len(other_info) == 2:
                layout = other_info[0].strip()  # 户型，如 "3室2厅"
                size_direction = other_info[1].strip()  # 朝向信息，如 "南 北"
            else:
                layout = other_info[0].strip()
                size_direction = ""

            size_direction_parts = size_direction.split()
            size = size_direction_parts[0] if len(size_direction_parts) > 0 else ''
            direction = ' '.join(size_direction_parts[1:]).strip() if len(size_direction_parts) > 1 else ''

            # 提取其他数据
            room_text = room.text
            img_src = image.get_attribute('data-original')  # 获取图片链接
            address_text = address.text
            price_text = price.text
            mean_text = mean.text.strip()  # 获取单价信息
            detail_link = room.get_attribute('href')
 
            # 将当前房源的数据添加到 data 列表中
            data.append([district_name, room_text, img_src, address_text, price_text, mean_text, floor_text, total_floors, layout, size, direction, detail_link])

# 将数据写入 CSV 文件
with open('ershoufang_data_hk.csv', mode='w', newline='', encoding='utf-8') as file:
    writer = csv.writer(file)
    writer.writerow(csv_columns)  # 写入列名
    writer.writerows(data)  # 写入所有房源数据

print("数据已保存到 'ershoufang_data_sz.csv' 文件中。")

# 关闭浏览器
driver.quit()