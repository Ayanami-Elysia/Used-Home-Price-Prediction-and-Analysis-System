from flask import Blueprint, jsonify, request, render_template
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from Predictive.predictive import predict_price, MODEL_PATH, PRICE_LABELS

predict_api = Blueprint('predict_api', __name__)


@predict_api.route('/predict', methods=['POST'])
def predict():
    try:
        d = request.get_json()
        city        = d.get('city', '')
        district    = d.get('district', '')
        floor       = d.get('floor', '中楼层')
        house_type  = d.get('houseType', '2室2厅')
        area        = float(d.get('area', 80))
        orientation = d.get('orientation', '南')
        total_floors= int(d.get('totalFloors', 20))

        if not os.path.exists(MODEL_PATH):
            return jsonify({'code': 400, 'msg': '模型尚未训练，请先训练模型'})

        price = predict_price(city, district, floor, house_type, area, orientation, total_floors)
        return jsonify({'code': 200, 'price': price, 'msg': '预测成功'})
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'预测失败：{str(e)}'})


@predict_api.route('/model_status', methods=['GET'])
def model_status():
    trained = os.path.exists(MODEL_PATH)
    return jsonify({'code': 200, 'trained': trained})
