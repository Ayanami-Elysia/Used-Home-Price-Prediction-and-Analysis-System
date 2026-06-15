from flask import Blueprint, jsonify, request, session
from Dao.FeatureDao import (
    get_user_preference_dao, upsert_user_preference_dao, log_behavior_dao,
    house_price_history_dao, house_facilities_dao,
    list_favorites_dao, add_favorite_dao, remove_favorite_dao,
    list_compare_dao, add_compare_dao, clear_compare_dao,
    add_feedback_dao, list_feedback_by_user_dao, recommend_for_user_dao,
    _house_row_dict,
)
from Dao.HouseDao import GetHouseByIdDao, DashboardStatsDao

user_portal_api = Blueprint('user_portal_api', __name__)


def _uid():
    if not session.get('logged_in'):
        return None
    return session.get('user_id')


def _need_login():
    u = _uid()
    if u is None:
        return jsonify({'code': 401, 'msg': '请先登录'}), 401
    return None


@user_portal_api.route('/house_bundle/<int:house_id>', methods=['GET'])
def house_bundle(house_id):
    err = _need_login()
    if err:
        return err
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    row = GetHouseByIdDao(house_id)
    if not row:
        return jsonify({'code': 404, 'msg': '房源不存在'})
    return jsonify({
        'code': 200,
        'house': _house_row_dict(row),
        'price_history': house_price_history_dao(house_id, date_from, date_to),
        'facilities': house_facilities_dao(house_id),
    })


@user_portal_api.route('/preference', methods=['GET'])
def get_pref():
    err = _need_login()
    if err:
        return err
    p = get_user_preference_dao(_uid())
    return jsonify({'code': 200, 'data': p})


@user_portal_api.route('/preference', methods=['POST'])
def save_pref():
    err = _need_login()
    if err:
        return err
    d = request.get_json() or {}
    upsert_user_preference_dao(
        _uid(),
        city=d.get('preferred_city') or None,
        district=d.get('preferred_district') or None,
        price_min=d.get('price_min_wan'),
        price_max=d.get('price_max_wan'),
        house_type=d.get('house_type_pref') or None,
    )
    return jsonify({'code': 200, 'msg': '已保存偏好'})


@user_portal_api.route('/behavior', methods=['POST'])
def behavior():
    err = _need_login()
    if err:
        return err
    d = request.get_json() or {}
    log_behavior_dao(
        _uid(),
        d.get('action_type', 'view'),
        house_id=d.get('house_id'),
        action_detail=d.get('action_detail'),
    )
    return jsonify({'code': 200, 'msg': 'ok'})


@user_portal_api.route('/recommend', methods=['GET'])
def recommend():
    err = _need_login()
    if err:
        return err
    limit = int(request.args.get('limit', 8))
    data = recommend_for_user_dao(_uid(), limit=limit)
    return jsonify({'code': 200, 'data': data})


@user_portal_api.route('/favorites', methods=['GET'])
def favorites_list():
    err = _need_login()
    if err:
        return err
    return jsonify({'code': 200, 'data': list_favorites_dao(_uid())})


@user_portal_api.route('/favorites', methods=['POST'])
def favorites_add():
    err = _need_login()
    if err:
        return err
    d = request.get_json() or {}
    hid = d.get('house_id')
    if not hid:
        return jsonify({'code': 400, 'msg': '缺少 house_id'})
    add_favorite_dao(_uid(), int(hid))
    log_behavior_dao(_uid(), 'favorite', house_id=int(hid), action_detail='add')
    return jsonify({'code': 200, 'msg': '已收藏'})


@user_portal_api.route('/favorites/<int:house_id>', methods=['DELETE', 'POST'])
def favorites_remove(house_id):
    err = _need_login()
    if err:
        return err
    remove_favorite_dao(_uid(), house_id)
    return jsonify({'code': 200, 'msg': '已取消收藏'})


@user_portal_api.route('/compare', methods=['GET'])
def compare_list():
    err = _need_login()
    if err:
        return err
    return jsonify({'code': 200, 'data': list_compare_dao(_uid())})


@user_portal_api.route('/compare', methods=['POST'])
def compare_add():
    err = _need_login()
    if err:
        return err
    d = request.get_json() or {}
    hid = d.get('house_id')
    if not hid:
        return jsonify({'code': 400, 'msg': '缺少 house_id'})
    ok, msg = add_compare_dao(_uid(), int(hid))
    if not ok:
        return jsonify({'code': 400, 'msg': msg})
    return jsonify({'code': 200, 'msg': '已加入对比'})


@user_portal_api.route('/compare/clear', methods=['POST'])
def compare_clear():
    err = _need_login()
    if err:
        return err
    clear_compare_dao(_uid())
    return jsonify({'code': 200, 'msg': '已清空对比'})


@user_portal_api.route('/feedback', methods=['POST'])
def feedback_add():
    err = _need_login()
    if err:
        return err
    d = request.get_json() or {}
    add_feedback_dao(
        _uid(),
        d.get('house_id'),
        d.get('rating'),
        d.get('comment', ''),
        d.get('source_type', 'recommend'),
    )
    return jsonify({'code': 200, 'msg': '感谢您的反馈'})


@user_portal_api.route('/feedback', methods=['GET'])
def feedback_list():
    err = _need_login()
    if err:
        return err
    return jsonify({'code': 200, 'data': list_feedback_by_user_dao(_uid())})


@user_portal_api.route('/decision_hint', methods=['GET'])
def decision_hint():
    """购房决策：结合全库统计与用户偏好给出简要建议"""
    err = _need_login()
    if err:
        return err
    dash = DashboardStatsDao()
    pref = get_user_preference_dao(_uid())
    s = dash['summary']
    total, avg_p = s[0], float(s[1]) if s[1] else 0
    lines = [
        f'当前库内共 {total} 条挂牌样本，整体均价约 {avg_p:.0f} 万元。',
        '建议结合「房价历史」选择时间区间，关注近月走势是否与心理价位匹配。',
        '可使用对比功能横向比较面积、单价与配套距离，避免单一指标决策。',
    ]
    if pref and pref.get('preferred_district'):
        lines.append(f"您偏好区域：{pref.get('preferred_district')}，推荐列表已按偏好优先排序。")
    return jsonify({'code': 200, 'data': {'hints': lines}})


@user_portal_api.route('/viz_links', methods=['GET'])
def viz_links():
    """可视化入口：跳转现有大盘/价格因素/预测页"""
    err = _need_login()
    if err:
        return err
    return jsonify({
        'code': 200,
        'data': {
            'dashboard': '/dashboard',
            'price_factor': '/pricefactor',
            'house_analysis': '/houseanalysis',
            'predict': '/predict',
            'property': '/propertyanalysis',
        },
        'note': '图表、热力与趋势请在以上页面查看；房价历史请使用本页时间范围查询。',
    })
