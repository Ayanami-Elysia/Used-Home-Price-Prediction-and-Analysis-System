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
options.add_argument(
    "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0")

# 启动浏览器
service = Service(chrome_driver_path)
driver = webdriver.Chrome(service=service, options=options)

# 打开登录页面，等待手动登录
driver.get('https://gz.ke.com/ershoufang/')
print("请手动登录，然后按Enter键继续...")
input()  # 等待用户手动登录并按下Enter键

# 定义区域简写和全拼的映射字典
districts = {
    'tianhe': '天河区',
    'yuexiu': '越秀区',
    'liwan': '荔湾区',
    'haizhu': '海珠区',
    'panyu': '番禺区',
    'baiyun': '白云区',
    'huangpugz': '黄埔区',
    'conghua': '从化区',
    'zengcheng': '增城区',
    'huadou': '花都区',
    'nansha': '南沙区',
    'nanhai': '南海区',
    'shunde': '顺德区'
}

# 每个区爬取的页数
pages_to_scrape = 15

# 定义 CSV 文件的列名
csv_columns = ['区', '房源', '图片链接', '地址', '价格', '单价', '楼层', '总楼层', '户型', '面积', '朝向', '详情链接']

# 创建一个列表来存储所有爬取的数据
data = []

for district, district_name in districts.items():
    print(f"正在爬取 {district_name} 的数据...")
    for page in range(1, pages_to_scrape + 1):
        url = f'https://gz.ke.com/ershoufang/{district}/pg{page}/'
        driver.get(url)

        # 滚动到页面底部多次，以确保所有内容加载完成
        last_height = driver.execute_script("return document.body.scrollHeight")
        while True:
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(5)  # 等待页面加载更多内容
            new_height = driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                break
            last_height = new_height

        # 等待页面加载完成
        time.sleep(5)

        # 获取房源信息
        room_elements = driver.find_elements(By.XPATH,
                                             '//*[@id="beike"]/div[1]/div[4]/div[1]/div[4]/ul/li/div/div[1]/a')
        image_elements = driver.find_elements(By.XPATH,
                                              '//*[@id="beike"]/div[1]/div[4]/div[1]/div[4]/ul/li/a/img[1]')
        address_elements = driver.find_elements(By.XPATH,
                                                '//*[@id="beike"]/div[1]/div[4]/div[1]/div[4]/ul/li/div/div[2]/div[1]/div/a')
        price_elements = driver.find_elements(By.XPATH,
                                              '//*[@id="beike"]/div[1]/div[4]/div[1]/div[4]/ul/li/div/div[2]/div[5]/div[1]/span')
        mean_elements = driver.find_elements(By.XPATH,
                                             '//*[@id="beike"]/div[1]/div[4]/div[1]/div[4]/ul/li/div/div[2]/div[5]/div[2]/span')
        details_elements = driver.find_elements(By.XPATH,
                                                '//*[@id="beike"]/div[1]/div[4]/div[1]/div[4]/ul/li/div/div[2]/div[2]')

        # 解析并保存信息
        for detail, room, image, address, price, mean in zip(details_elements, room_elements, image_elements,
                                                             address_elements, price_elements, mean_elements):
            detail_text = detail.text.strip()
            floor_parts = detail_text.split('(')
            floor_text = floor_parts[0].strip()
            total_floors = floor_parts[1].replace(')', '').strip() if len(floor_parts) > 1 else ""

            other_info = floor_parts[-1].strip().split('|')
            layout = other_info[0].strip()
            size_direction = other_info[1].strip() if len(other_info) > 1 else ""

            size_direction_parts = size_direction.split()
            size = size_direction_parts[0] if len(size_direction_parts) > 0 else ''
            direction = ' '.join(size_direction_parts[1:]).strip() if len(size_direction_parts) > 1 else ''

            room_text = room.text
            img_src = image.get_attribute('data-original')
            address_text = address.text
            price_text = price.text
            mean_text = mean.text.strip()
            detail_link = room.get_attribute('href')

            data.append(
                [district_name, room_text, img_src, address_text, price_text, mean_text, floor_text, total_floors,
                 layout, size, direction, detail_link])

# 将数据写入 CSV 文件
with open('ershoufang_data_hk_gz.csv', mode='w', newline='', encoding='utf-8') as file:
    writer = csv.writer(file)
    writer.writerow(csv_columns)
    writer.writerows(data)

print("数据已保存到 'ershoufang_data_gz.csv' 文件中。")

# 关闭浏览器
driver.quit()
