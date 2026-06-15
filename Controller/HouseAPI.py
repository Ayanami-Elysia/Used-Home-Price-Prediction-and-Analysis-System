from flask import Blueprint, jsonify, request, render_template
from Dao.HouseDao import *

house_api = Blueprint('house_api', __name__)


# ──────────────────────────────────────────────
# 房屋列表（分页+搜索）
# ──────────────────────────────────────────────
@house_api.route('/list', methods=['POST'])
def house_list():
    data = request.get_json()
    city = data.get('city', '')
    district = data.get('district', '')
    page = data.get('page', 1)
    limit = data.get('limit', 20)
    res = ListHouseDao(city=city, district=district, page=page, limit=limit)
    rows = []
    for r in res['data']:
        rows.append({
            'id': r[0], 'city': r[1], 'district': r[2], 'property': r[3],
            'img': r[4], 'address': r[5], 'price': r[6], 'unitPrice': r[7],
            'floor': r[8], 'totalFloors': r[9], 'houseType': r[10],
            'area': r[11], 'orientation': r[12], 'link': r[13]
        })
    return jsonify({'code': 200, 'msg': '查询成功', 'data': rows, 'total': res['total']})


# ──────────────────────────────────────────────
# 新增房屋
# ──────────────────────────────────────────────
@house_api.route('/add', methods=['POST'])
def house_add():
    try:
        d = request.get_json()
        AddHouseDao(
            d.get('city'), d.get('district'), d.get('property'), d.get('img'),
            d.get('address'), d.get('price'), d.get('unitPrice'), d.get('floor'),
            d.get('totalFloors'), d.get('houseType'), d.get('area'),
            d.get('orientation'), d.get('link')
        )
        return jsonify({'code': 200, 'msg': '新增成功'})
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'新增失败：{str(e)}'})


# ──────────────────────────────────────────────
# 编辑页面（GET — 返回模板）
# ──────────────────────────────────────────────
@house_api.route('/editpage', methods=['GET'])
def house_edit_page():
    house_id = request.args.get('id')
    row = GetHouseByIdDao(house_id)
    house = {
        'id': row[0], 'city': row[1], 'district': row[2], 'property': row[3],
        'img': row[4], 'address': row[5], 'price': row[6], 'unitPrice': row[7],
        'floor': row[8], 'totalFloors': row[9], 'houseType': row[10],
        'area': row[11], 'orientation': row[12], 'link': row[13]
    }
    return render_template('edithouse.html', house=house)


# ──────────────────────────────────────────────
# 修改房屋
# ──────────────────────────────────────────────
@house_api.route('/edit', methods=['POST'])
def house_edit():
    try:
        d = request.get_json()
        UpdateHouseDao(
            d.get('id'), d.get('city'), d.get('district'), d.get('property'), d.get('img'),
            d.get('address'), d.get('price'), d.get('unitPrice'), d.get('floor'),
            d.get('totalFloors'), d.get('houseType'), d.get('area'),
            d.get('orientation'), d.get('link')
        )
        return jsonify({'code': 200, 'msg': '修改成功'})
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'修改失败：{str(e)}'})


# ──────────────────────────────────────────────
# 删除房屋
# ──────────────────────────────────────────────
@house_api.route('/delete/<int:house_id>', methods=['POST'])
def house_delete(house_id):
    try:
        DeleteHouseDao(house_id)
        return jsonify({'code': 200, 'msg': '删除成功'})
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'删除失败：{str(e)}'})


# ──────────────────────────────────────────────
# 分析：地区分布
# ──────────────────────────────────────────────
@house_api.route('/analysis/district', methods=['GET'])
def analysis_district():
    city = request.args.get('city', '')
    data = AnalysisDistrictDao(city if city else None)
    return jsonify({'code': 200, 'data': [{'name': r[0], 'value': r[1]} for r in data]})


# ──────────────────────────────────────────────
# 分析：楼层均价
# ──────────────────────────────────────────────
@house_api.route('/analysis/floor_price', methods=['GET'])
def analysis_floor_price():
    city = request.args.get('city', '')
    data = AnalysisFloorPriceDao(city if city else None)
    return jsonify({'code': 200, 'data': [{'floor': r[0], 'avg_price': float(r[1])} for r in data]})


# ──────────────────────────────────────────────
# 分析：朝向分布
# ──────────────────────────────────────────────
@house_api.route('/analysis/orientation', methods=['GET'])
def analysis_orientation():
    city = request.args.get('city', '')
    data = AnalysisOrientationDao(city if city else None)
    return jsonify({'code': 200, 'data': [{'name': r[0], 'value': r[1]} for r in data]})


# ──────────────────────────────────────────────
# 分析：面积分布
# ──────────────────────────────────────────────
@house_api.route('/analysis/area', methods=['GET'])
def analysis_area():
    city = request.args.get('city', '')
    data = AnalysisAreaDao(city if city else None)
    return jsonify({'code': 200, 'data': [{'range': r[0], 'count': r[1]} for r in data]})


# ──────────────────────────────────────────────
# 城市列表
# ──────────────────────────────────────────────
@house_api.route('/cities', methods=['GET'])
def city_list():
    data = GetCityListDao()
    return jsonify({'code': 200, 'data': data})


# ──────────────────────────────────────────────
# 首页搜索接口（支持城市/区域/价格区间/户型）
# ──────────────────────────────────────────────
@house_api.route('/search', methods=['POST'])
def house_search():
    d         = request.get_json()
    city      = d.get('city', '')
    district  = d.get('district', '')
    price_min = d.get('priceMin')
    price_max = d.get('priceMax')
    house_type= d.get('houseType', '')
    page      = d.get('page', 1)
    limit     = d.get('limit', 12)
    res = SearchHouseDao(city=city, district=district,
                         price_min=price_min, price_max=price_max,
                         house_type=house_type, page=page, limit=limit)
    rows = []
    for r in res['data']:
        rows.append({
            'id': r[0], 'city': r[1], 'district': r[2], 'property': r[3],
            'img': r[4], 'address': r[5], 'price': r[6], 'unitPrice': r[7],
            'floor': r[8], 'totalFloors': r[9], 'houseType': r[10],
            'area': r[11], 'orientation': r[12], 'link': r[13]
        })
    return jsonify({'code': 200, 'data': rows, 'total': res['total']})
# ──────────────────────────────────────────────
@house_api.route('/analysis/property', methods=['GET'])
def analysis_property():
    city  = request.args.get('city', '')
    limit = int(request.args.get('limit', 80))
    data  = AnalysisPropertyDao(city if city else None, limit=limit)
    return jsonify({'code': 200, 'data': [
        {'name': r[0], 'value': r[1], 'avg_price': float(r[2]) if r[2] else 0}
        for r in data
    ]})


# ──────────────────────────────────────────────
# 小区详情
# ──────────────────────────────────────────────
@house_api.route('/analysis/property_detail', methods=['GET'])
def analysis_property_detail():
    prop = request.args.get('property', '')
    city = request.args.get('city', '')
    if not prop:
        return jsonify({'code': 400, 'msg': '缺少 property 参数'})
    res = PropertyDetailDao(prop, city if city else None)
    s = res['summary']
    return jsonify({
        'code': 200,
        'summary': {
            'cnt': s[0], 'avg_price': float(s[1]) if s[1] else 0,
            'max_price': float(s[2]) if s[2] else 0,
            'min_price': float(s[3]) if s[3] else 0,
            'avg_area':  float(s[4]) if s[4] else 0
        },
        'htypes': [{'name': r[0], 'value': r[1]} for r in res['htypes']],
        'floors': [{'name': r[0], 'value': r[1]} for r in res['floors']]
    })


# ──────────────────────────────────────────────
# 仪表盘统计
# ──────────────────────────────────────────────
@house_api.route('/dashboard', methods=['GET'])
def dashboard():
    res = DashboardStatsDao()
    s = res['summary']
    city_stats = [{'city': r[0], 'cnt': r[1], 'avg_price': float(r[2]) if r[2] else 0} for r in res['city_stats']]
    return jsonify({
        'code': 200,
        'summary': {'total': s[0], 'avg_price': float(s[1]) if s[1] else 0,
                    'max_price': float(s[2]) if s[2] else 0, 'min_price': float(s[3]) if s[3] else 0},
        'city_stats': city_stats
    })


# ──────────────────────────────────────────────
# 价格因素：户型
# ──────────────────────────────────────────────
@house_api.route('/price/housetype', methods=['GET'])
def price_by_housetype():
    city = request.args.get('city', '')
    data = PriceByHouseTypeDao(city if city else None)
    return jsonify({'code': 200, 'data': [{'name': r[0], 'avg_price': float(r[1]), 'cnt': r[2]} for r in data]})


# ──────────────────────────────────────────────
# 价格因素：面积
# ──────────────────────────────────────────────
@house_api.route('/price/area', methods=['GET'])
def price_by_area():
    city = request.args.get('city', '')
    data = PriceByAreaDao(city if city else None)
    return jsonify({'code': 200, 'data': [{'range': r[0], 'avg_price': float(r[1]), 'cnt': r[2]} for r in data]})


# ──────────────────────────────────────────────
# 价格因素：朝向
# ──────────────────────────────────────────────
@house_api.route('/price/orientation', methods=['GET'])
def price_by_orientation():
    city = request.args.get('city', '')
    data = PriceByOrientationDao(city if city else None)
    return jsonify({'code': 200, 'data': [{'name': r[0], 'avg_price': float(r[1]), 'cnt': r[2]} for r in data]})


# ──────────────────────────────────────────────
# 价格因素：城市对比
# ──────────────────────────────────────────────
@house_api.route('/price/city', methods=['GET'])
def price_by_city():
    data = PriceByCityDao()
    return jsonify({'code': 200, 'data': [{'city': r[0], 'avg_price': float(r[1]),
                                            'min_price': float(r[2]), 'max_price': float(r[3])} for r in data]})


# ──────────────────────────────────────────────
# 价格因素：楼栋总层数
# ──────────────────────────────────────────────
@house_api.route('/price/totalfloors', methods=['GET'])
def price_by_totalfloors():
    city = request.args.get('city', '')
    data = PriceByTotalFloorsDao(city if city else None)
    return jsonify({'code': 200, 'data': [{'type': r[0], 'avg_price': float(r[1]), 'cnt': r[2]} for r in data]})
