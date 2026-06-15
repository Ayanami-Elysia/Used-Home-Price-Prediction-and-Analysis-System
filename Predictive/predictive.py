"""
predictive.py — 二手房价格预测模型（XGBoost）
特征：city/district/floor/houseType/area/orientation/totalFloors
目标：price（万元，回归）
"""
import os, re, time, pickle, warnings
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
warnings.filterwarnings('ignore')

import pymysql
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, label_binarize
from sklearn.metrics import (
    confusion_matrix, classification_report,
    roc_curve, auc, precision_recall_curve,
    average_precision_score, mean_absolute_error,
    mean_squared_error, r2_score
)
from xgboost import XGBRegressor

# ── 路径 ──────────────────────────────────────────────────
BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, 'xgb_model.pkl')
LE_PATH    = os.path.join(BASE_DIR, 'label_encoders.pkl')
STATIC_DIR = os.path.join(BASE_DIR, '..', 'static', 'predictive')
os.makedirs(STATIC_DIR, exist_ok=True)

# ── 中文字体 ───────────────────────────────────────────────
for _fn in ['simhei.ttf', 'msyh.ttc', 'msyh.ttf']:
    _fp = os.path.join(os.environ.get('WINDIR','C:/Windows'), 'Fonts', _fn)
    if os.path.exists(_fp):
        plt.rcParams['font.family'] = fm.FontProperties(fname=_fp).get_name()
        break
plt.rcParams['axes.unicode_minus'] = False

# ── 价格分级 ───────────────────────────────────────────────
PRICE_BINS   = [0, 100, 200, 400, 800, 99999]
PRICE_LABELS = ['低价(<=100)', '中低(101-200)', '中高(201-400)', '高价(401-800)', '豪宅(>800)']

def price_to_class(p):
    for i, b in enumerate(PRICE_BINS[1:]):
        if p <= b:
            return i
    return len(PRICE_LABELS) - 1

# ── 特征列 ────────────────────────────────────────────────
CAT_COLS     = ['city', 'district', 'orientation']
FEATURE_COLS = ['city_enc','district_enc','orientation_enc',
                'floor_code','rooms','halls','area_num','total_floors_num']
FEATURE_CN   = ['城市','区域','朝向','楼层','卧室数','厅室数','面积(m2)','总楼层数']

# ── 1. 数据加载 ───────────────────────────────────────────
def load_data():
    conn = pymysql.connect(host='localhost', port=3306, user='root',
                           passwd='123456', db='26py_p92573', charset='utf8mb4')
    sql = """
        SELECT city,district,floor,houseType,area,orientation,totalFloors,price
        FROM ershoufang_data
        WHERE price IS NOT NULL
          AND area IS NOT NULL AND area != ''
          AND floor IS NOT NULL AND floor != ''
          AND houseType IS NOT NULL AND houseType != ''
    """
    df = pd.read_sql(sql, conn)
    conn.close()
    return df

# ── 2. 特征工程 ───────────────────────────────────────────
def extract_features(df):
    df = df.copy()
    df['area_num']         = df['area'].str.extract(r'([\d\.]+)').astype(float)
    df['total_floors_num'] = df['totalFloors'].str.extract(r'(\d+)').astype(float)
    floor_map = {'低楼层':1,'中楼层':2,'高楼层':3}
    df['floor_code'] = df['floor'].map(floor_map).fillna(2)
    df['rooms'] = df['houseType'].str.extract(r'(\d+)室').astype(float).fillna(1)
    df['halls'] = df['houseType'].str.extract(r'(\d+)厅').astype(float).fillna(1)
    return df

def encode_categories(df, encoders=None, fit=True):
    if encoders is None:
        encoders = {}
    for col in CAT_COLS:
        df[col] = df[col].fillna('未知').astype(str)
        if fit:
            le = LabelEncoder()
            df[col+'_enc'] = le.fit_transform(df[col])
            encoders[col] = le
        else:
            le = encoders[col]
            df[col+'_enc'] = df[col].apply(
                lambda x: int(le.transform([x])[0]) if x in le.classes_ else -1)
    return df, encoders

# ── 3. 训练 ───────────────────────────────────────────────
def train_model():
    print('加载数据...')
    df = load_data()
    print(f'共 {len(df)} 条记录')
    df = extract_features(df)
    df, encoders = encode_categories(df, fit=True)
    df = df.dropna(subset=FEATURE_COLS+['price'])
    X = df[FEATURE_COLS].values.astype(float)
    y = df['price'].values.astype(float)
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42)
    model = XGBRegressor(n_estimators=500, max_depth=6, learning_rate=0.05,
                         subsample=0.8, colsample_bytree=0.8,
                         random_state=42, n_jobs=-1, tree_method='hist')
    print('训练中...')
    model.fit(X_tr, y_tr, eval_set=[(X_te, y_te)], verbose=False)
    with open(MODEL_PATH,'wb') as f: pickle.dump(model, f)
    with open(LE_PATH,'wb') as f:    pickle.dump(encoders, f)
    print('模型已保存')
    y_pred = model.predict(X_te)
    print(f'MAE={mean_absolute_error(y_te,y_pred):.2f}  '
          f'RMSE={np.sqrt(mean_squared_error(y_te,y_pred)):.2f}  '
          f'R2={r2_score(y_te,y_pred):.4f}')
    return model, encoders, X_te, y_te, y_pred, df

# ── 4. 推理接口 ───────────────────────────────────────────
def load_model():
    with open(MODEL_PATH,'rb') as f: model = pickle.load(f)
    with open(LE_PATH,'rb') as f:    encoders = pickle.load(f)
    return model, encoders

def predict_price(city, district, floor, house_type, area, orientation, total_floors):
    model, encoders = load_model()
    row = {'city':city,'district':district,'floor':floor,'houseType':house_type,
           'area':str(area)+'平米','orientation':orientation,
           'totalFloors':'共'+str(total_floors)+'层'}
    df = pd.DataFrame([row])
    df = extract_features(df)
    df, _ = encode_categories(df, encoders=encoders, fit=False)
    df[FEATURE_COLS] = df[FEATURE_COLS].fillna(-1)
    pred = float(model.predict(df[FEATURE_COLS].values.astype(float))[0])
    return round(max(pred, 1), 2)

# ── 5. 图表辅助 ───────────────────────────────────────────
def _save(fig, name):
    path = os.path.join(STATIC_DIR, name)
    fig.savefig(path, dpi=120, bbox_inches='tight')
    plt.close(fig)
    print(f'  -> {name}')

def _soft_score(y_pred):
    centers = [50,150,300,600,1200]
    spread  = 120
    n = len(y_pred)
    nc = len(PRICE_LABELS)
    S = np.zeros((n, nc))
    for i,p in enumerate(y_pred):
        for c in range(nc):
            S[i,c] = max(0, 1 - abs(p-centers[c])/spread)
        s = S[i].sum()
        if s > 0: S[i] /= s
    return S

# ── 6. 特征重要性 ─────────────────────────────────────────
def plot_feature_importance(model):
    imp = model.feature_importances_
    idx = np.argsort(imp)
    fig,ax = plt.subplots(figsize=(8,5))
    ax.barh([FEATURE_CN[i] for i in idx], imp[idx], color='#4b6cb7')
    ax.set_title('特征重要性', fontsize=14)
    ax.set_xlabel('Importance')
    _save(fig,'feature_importance.png')

# ── 7. 预测 vs 真实 ───────────────────────────────────────
def plot_pred_vs_true(y_te, y_pred):
    r2 = r2_score(y_te, y_pred)
    fig,ax = plt.subplots(figsize=(7,6))
    ax.scatter(y_te, y_pred, alpha=0.25, s=6, color='#4b6cb7')
    mn,mx = min(y_te.min(),y_pred.min()), max(y_te.max(),y_pred.max())
    ax.plot([mn,mx],[mn,mx],'r--',lw=1.5)
    ax.set_xlabel('真实价格(万元)'); ax.set_ylabel('预测价格(万元)')
    ax.set_title(f'预测 vs 真实   R²={r2:.4f}', fontsize=13)
    _save(fig,'pred_vs_true.png')

# ── 8. 残差分布 ───────────────────────────────────────────
def plot_residual(y_te, y_pred):
    res = y_pred - y_te
    fig,ax = plt.subplots(figsize=(7,5))
    ax.hist(res, bins=60, color='#36a85e', edgecolor='white', linewidth=0.4)
    ax.axvline(0, color='red', lw=1.5, linestyle='--')
    ax.set_xlabel('残差(万元)'); ax.set_ylabel('频数')
    ax.set_title('残差分布', fontsize=13)
    _save(fig,'residual.png')

# ── 9. 混淆矩阵 ───────────────────────────────────────────
def plot_confusion_matrix(y_te, y_pred):
    y_tc = np.array([price_to_class(p) for p in y_te])
    y_pc = np.array([price_to_class(p) for p in y_pred])
    cm = confusion_matrix(y_tc, y_pc)
    fig,ax = plt.subplots(figsize=(7,6))
    im = ax.imshow(cm, cmap='Blues')
    fig.colorbar(im, ax=ax)
    ax.set_xticks(range(len(PRICE_LABELS))); ax.set_yticks(range(len(PRICE_LABELS)))
    ax.set_xticklabels(PRICE_LABELS, rotation=30, ha='right', fontsize=8)
    ax.set_yticklabels(PRICE_LABELS, fontsize=8)
    for i in range(len(PRICE_LABELS)):
        for j in range(len(PRICE_LABELS)):
            ax.text(j,i,str(cm[i,j]),ha='center',va='center',fontsize=8,
                    color='white' if cm[i,j]>cm.max()/2 else 'black')
    ax.set_xlabel('预测'); ax.set_ylabel('真实')
    ax.set_title('价格分级混淆矩阵', fontsize=13)
    _save(fig,'confusion_matrix.png')
    print('\n分类报告：')
    print(classification_report(y_tc, y_pc, target_names=PRICE_LABELS, zero_division=0))
    return y_tc, y_pc

# ── 10. ROC 曲线 ──────────────────────────────────────────
def plot_roc(y_te, y_pred):
    nc = len(PRICE_LABELS)
    y_bin = label_binarize([price_to_class(p) for p in y_te], classes=list(range(nc)))
    S = _soft_score(y_pred)
    colors = ['#4b6cb7','#36a85e','#e07c39','#c95b8c','#8e6bbf']
    fig,ax = plt.subplots(figsize=(7,6))
    aucs = []
    for i in range(nc):
        fpr,tpr,_ = roc_curve(y_bin[:,i], S[:,i])
        a = auc(fpr,tpr); aucs.append(a)
        ax.plot(fpr,tpr,color=colors[i],lw=1.5,label=f'{PRICE_LABELS[i]} AUC={a:.3f}')
    ax.plot([0,1],[0,1],'k--',lw=0.8)
    mAP = float(np.mean(aucs))
    ax.set_title(f'ROC 曲线  mAP={mAP:.3f}', fontsize=13)
    ax.set_xlabel('FPR'); ax.set_ylabel('TPR')
    ax.legend(fontsize=8, loc='lower right')
    _save(fig,'roc_curve.png')
    print(f'mAP={mAP:.4f}')
    return mAP

# ── 11. PR 曲线 ───────────────────────────────────────────
def plot_pr(y_te, y_pred):
    nc = len(PRICE_LABELS)
    y_bin = label_binarize([price_to_class(p) for p in y_te], classes=list(range(nc)))
    S = _soft_score(y_pred)
    colors = ['#4b6cb7','#36a85e','#e07c39','#c95b8c','#8e6bbf']
    fig,ax = plt.subplots(figsize=(7,6))
    for i in range(nc):
        pr,rc,_ = precision_recall_curve(y_bin[:,i], S[:,i])
        ap = average_precision_score(y_bin[:,i], S[:,i])
        ax.plot(rc,pr,color=colors[i],lw=1.5,label=f'{PRICE_LABELS[i]} AP={ap:.3f}')
    ax.set_title('PR 曲线', fontsize=13)
    ax.set_xlabel('Recall'); ax.set_ylabel('Precision')
    ax.legend(fontsize=8, loc='upper right')
    _save(fig,'pr_curve.png')

# ── 12. 推理速度 / 参数量 / FLOPs ────────────────────────
def report_model_stats(model, X_te):
    # 推理速度
    N = 1000
    sample = X_te[:N]
    t0 = time.perf_counter()
    for _ in range(10):
        model.predict(sample)
    elapsed = (time.perf_counter()-t0)/10
    ms_per_sample = elapsed/N*1000

    # 参数量（叶子值 + 分裂阈值近似）
    booster = model.get_booster()
    dump = booster.get_dump()
    n_trees = len(dump)
    # 每棵树节点数
    total_nodes = sum(t.count('\n') for t in dump)
    n_features = len(FEATURE_COLS)

    # FLOPs 近似（每个样本：遍历所有树的节点比较次数）
    avg_nodes = total_nodes / max(n_trees,1)
    flops_per_sample = n_trees * avg_nodes  # 每棵树平均节点次比较

    print('\n======= 模型统计 =======')
    print(f'  树数量       : {n_trees}')
    print(f'  总节点数     : {total_nodes}')
    print(f'  特征数       : {n_features}')
    print(f'  推理速度     : {ms_per_sample:.4f} ms/样本  ({1000/ms_per_sample:.0f} 样本/秒)')
    print(f'  FLOPs(近似)  : {flops_per_sample:.0f} ops/样本')
    print('========================')
    return {
        'n_trees': n_trees,
        'total_nodes': total_nodes,
        'ms_per_sample': round(ms_per_sample,4),
        'flops': round(flops_per_sample,0)
    }

# ── 13. main ─────────────────────────────────────────────
def main():
    model, encoders, X_te, y_te, y_pred, df = train_model()
    print('\n生成评估图表...')
    plot_feature_importance(model)
    plot_pred_vs_true(y_te, y_pred)
    plot_residual(y_te, y_pred)
    plot_confusion_matrix(y_te, y_pred)
    plot_roc(y_te, y_pred)
    plot_pr(y_te, y_pred)
    report_model_stats(model, X_te)
    print('\n全部完成，图表保存至 static/predictive/')

if __name__ == '__main__':
    main()
