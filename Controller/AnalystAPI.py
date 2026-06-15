from flask import Blueprint, jsonify, request, session
from Dao.FeatureDao import (
    analyst_list_reports_dao, analyst_create_report_dao, analyst_set_report_shared_dao,
    analyst_list_models_dao, analyst_upsert_model_dao,
    analyst_list_anomalies_dao, analyst_ack_anomaly_dao, analyst_mining_summary_dao,
)

analyst_api = Blueprint('analyst_api', __name__)


def _need_analyst():
    if not session.get('logged_in'):
        return jsonify({'code': 401, 'msg': '请先登录'}), 401
    if session.get('role_key') != 'analyst':
        return jsonify({'code': 403, 'msg': '需要分析师账号'}), 403
    return None


@analyst_api.route('/mining/summary', methods=['GET'])
def mining_summary():
    err = _need_analyst()
    if err:
        return err
    return jsonify({'code': 200, 'data': analyst_mining_summary_dao()})


@analyst_api.route('/reports', methods=['GET'])
def reports_list():
    err = _need_analyst()
    if err:
        return err
    return jsonify({'code': 200, 'data': analyst_list_reports_dao()})


@analyst_api.route('/reports', methods=['POST'])
def reports_create():
    err = _need_analyst()
    if err:
        return err
    d = request.get_json() or {}
    rid = analyst_create_report_dao(
        session.get('user_id'),
        d.get('title', '未命名报告'),
        d.get('summary', ''),
        d.get('content') or {},
    )
    return jsonify({'code': 200, 'msg': '已创建', 'id': rid})


@analyst_api.route('/reports/<int:rid>/share', methods=['POST'])
def reports_share(rid):
    err = _need_analyst()
    if err:
        return err
    d = request.get_json() or {}
    analyst_set_report_shared_dao(rid, bool(d.get('shared', True)))
    return jsonify({'code': 200, 'msg': '已更新分享状态'})


@analyst_api.route('/models', methods=['GET'])
def models_list():
    err = _need_analyst()
    if err:
        return err
    return jsonify({'code': 200, 'data': analyst_list_models_dao()})


@analyst_api.route('/models', methods=['POST'])
def models_save():
    err = _need_analyst()
    if err:
        return err
    d = request.get_json() or {}
    analyst_upsert_model_dao(
        d.get('name', 'model'),
        d.get('version', 'v1'),
        d.get('metrics') or {},
        d.get('status', 'draft'),
    )
    return jsonify({'code': 200, 'msg': '已保存模型记录'})


@analyst_api.route('/anomalies', methods=['GET'])
def anomalies_list():
    err = _need_analyst()
    if err:
        return err
    only_open = request.args.get('only_open', '1') == '1'
    return jsonify({'code': 200, 'data': analyst_list_anomalies_dao(only_open=only_open)})


@analyst_api.route('/anomalies/<int:aid>/ack', methods=['POST'])
def anomalies_ack(aid):
    err = _need_analyst()
    if err:
        return err
    analyst_ack_anomaly_dao(aid)
    return jsonify({'code': 200, 'msg': '已确认处理'})
