-- 二手房系统：用户端与分析师端扩展表结构及示例数据
-- 数据库：26py_p92573（与项目 Dao 配置一致）
-- 执行前请已存在 py_user、ershoufang_data 表

SET NAMES utf8mb4;

-- ─── 用户偏好（个性化推荐） ───
CREATE TABLE IF NOT EXISTS py_user_preference (
    user_id           INT NOT NULL PRIMARY KEY,
    preferred_city    VARCHAR(50) DEFAULT NULL,
    preferred_district VARCHAR(100) DEFAULT NULL,
    price_min_wan     DECIMAL(12,2) DEFAULT NULL,
    price_max_wan     DECIMAL(12,2) DEFAULT NULL,
    house_type_pref   VARCHAR(50) DEFAULT NULL,
    updated_at        DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ─── 用户行为（浏览/搜索/点击） ───
CREATE TABLE IF NOT EXISTS py_user_behavior (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    user_id       INT NOT NULL,
    house_id      INT DEFAULT NULL,
    action_type   VARCHAR(32) NOT NULL COMMENT 'search,view,click,favorite',
    action_detail VARCHAR(512) DEFAULT NULL,
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    KEY idx_user_time (user_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ─── 房价历史（时限筛选、走势） ───
CREATE TABLE IF NOT EXISTS house_price_history (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    house_id     INT NOT NULL,
    price        INT NOT NULL COMMENT '万元为单位，与 ershoufang_data.price 一致',
    record_date  DATE NOT NULL,
    KEY idx_house_date (house_id, record_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ─── 周边配套 ───
CREATE TABLE IF NOT EXISTS house_facility (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    house_id       INT NOT NULL,
    facility_type  VARCHAR(32) DEFAULT NULL COMMENT 'metro,school,hospital,mall',
    name           VARCHAR(128) DEFAULT NULL,
    distance_m     INT DEFAULT NULL,
    KEY idx_house (house_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ─── 收藏 ───
CREATE TABLE IF NOT EXISTS py_favorite (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT NOT NULL,
    house_id   INT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_user_house (user_id, house_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ─── 对比清单 ───
CREATE TABLE IF NOT EXISTS py_compare (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT NOT NULL,
    house_id   INT NOT NULL,
    sort_order TINYINT DEFAULT 0,
    UNIQUE KEY uk_user_compare_house (user_id, house_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ─── 反馈与评价 ───
CREATE TABLE IF NOT EXISTS py_feedback (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT NOT NULL,
    house_id    INT DEFAULT NULL,
    rating      TINYINT DEFAULT NULL COMMENT '1-5',
    comment     VARCHAR(1000) DEFAULT NULL,
    source_type VARCHAR(32) DEFAULT 'recommend',
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    KEY idx_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ─── 分析师：报告 ───
CREATE TABLE IF NOT EXISTS analyst_report (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    analyst_id   INT NOT NULL,
    title        VARCHAR(200) DEFAULT NULL,
    summary      VARCHAR(1000) DEFAULT NULL,
    content_json JSON DEFAULT NULL,
    is_shared    TINYINT(1) DEFAULT 0,
    created_at   DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ─── 分析师：模型版本 ───
CREATE TABLE IF NOT EXISTS analyst_model (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    name         VARCHAR(100) NOT NULL,
    version      VARCHAR(32) DEFAULT NULL,
    metrics_json JSON DEFAULT NULL,
    status       VARCHAR(32) DEFAULT 'draft' COMMENT 'draft,training,deployed',
    updated_at   DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ─── 分析师：异常与预警 ───
CREATE TABLE IF NOT EXISTS analyst_anomaly (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    city          VARCHAR(50) DEFAULT NULL,
    district      VARCHAR(100) DEFAULT NULL,
    anomaly_type  VARCHAR(64) DEFAULT NULL,
    detail_json   JSON DEFAULT NULL,
    severity      TINYINT DEFAULT 1,
    detected_at   DATE DEFAULT NULL,
    acknowledged  TINYINT(1) DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ========== 示例数据 ==========

-- 分析师账号（密码 123456，与现有系统一致；若已存在则跳过）
INSERT INTO py_user (username, password, nickname, role)
SELECT 'analyst1', '123456', '演示分析师', 'analyst'
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM py_user WHERE username = 'analyst1');

-- 为已有房源生成简单价格历史（近 6 个月 + 当前），便于时限筛选演示
INSERT INTO house_price_history (house_id, price, record_date)
SELECT e.id,
       GREATEST(1, e.price - FLOOR(10 * RAND())),
       DATE_SUB(CURDATE(), INTERVAL 180 DAY)
FROM ershoufang_data e
WHERE NOT EXISTS (SELECT 1 FROM house_price_history h WHERE h.house_id = e.id AND h.record_date = DATE_SUB(CURDATE(), INTERVAL 180 DAY))
LIMIT 30;

INSERT INTO house_price_history (house_id, price, record_date)
SELECT e.id,
       GREATEST(1, e.price - FLOOR(5 * RAND())),
       DATE_SUB(CURDATE(), INTERVAL 90 DAY)
FROM ershoufang_data e
WHERE NOT EXISTS (SELECT 1 FROM house_price_history h WHERE h.house_id = e.id AND h.record_date = DATE_SUB(CURDATE(), INTERVAL 90 DAY))
LIMIT 30;

INSERT INTO house_price_history (house_id, price, record_date)
SELECT e.id, e.price, CURDATE()
FROM ershoufang_data e
WHERE NOT EXISTS (SELECT 1 FROM house_price_history h WHERE h.house_id = e.id AND h.record_date = CURDATE())
LIMIT 40;

-- 配套（示例：绑定部分房源）
INSERT INTO house_facility (house_id, facility_type, name, distance_m)
SELECT e.id, 'metro', CONCAT('地铁·', e.district, '站'), 200 + FLOOR(800 * RAND())
FROM ershoufang_data e
WHERE NOT EXISTS (SELECT 1 FROM house_facility f WHERE f.house_id = e.id AND f.facility_type = 'metro')
LIMIT 25;

INSERT INTO house_facility (house_id, facility_type, name, distance_m)
SELECT e.id, 'school', '示范小学', 300 + FLOOR(500 * RAND())
FROM ershoufang_data e
WHERE NOT EXISTS (SELECT 1 FROM house_facility f WHERE f.house_id = e.id AND f.facility_type = 'school')
LIMIT 20;

-- 演示用模型与报告、异常（分析师工作台）
INSERT INTO analyst_model (name, version, metrics_json, status)
SELECT '房源协同过滤推荐', 'v1.2', CAST('{"ndcg@10":0.72,"mse":12.3}' AS JSON), 'deployed'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM analyst_model WHERE name = '房源协同过滤推荐' AND version = 'v1.2');

INSERT INTO analyst_report (analyst_id, title, summary, content_json, is_shared)
SELECT u.id,
       '2026年Q1区域均价简报',
       '核心区域均价环比变化与推荐效果摘要',
       CAST('{"sections":["区域对比","推荐CTR","价格带分布"]}' AS JSON),
       1
FROM py_user u
WHERE u.username = 'analyst1'
  AND NOT EXISTS (SELECT 1 FROM analyst_report r WHERE r.title = '2026年Q1区域均价简报')
LIMIT 1;

INSERT INTO analyst_anomaly (city, district, anomaly_type, detail_json, severity, detected_at, acknowledged)
SELECT c, d, t, j, s, dt, a FROM (
    SELECT '深圳' AS c, '南山区' AS d, '均价环比跳变' AS t, CAST('{"delta_pct":18.5,"window":"7d"}' AS JSON) AS j, 2 AS s, CURDATE() AS dt, 0 AS a
    UNION ALL SELECT '广州', '天河区', '挂牌量异常', CAST('{"zscore":2.8}' AS JSON), 1, CURDATE(), 0
    UNION ALL SELECT '海口', '龙华区', '低价房源集中', CAST('{"ratio":0.35}' AS JSON), 1, DATE_SUB(CURDATE(), INTERVAL 1 DAY), 0
) AS seed
WHERE (SELECT COUNT(*) FROM analyst_anomaly) = 0;
