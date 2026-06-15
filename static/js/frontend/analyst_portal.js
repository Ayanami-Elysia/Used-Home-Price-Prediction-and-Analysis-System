(function () {
    'use strict';

    var miningChart = null;

    function esc(s) {
        if (s == null) return '';
        var d = document.createElement('div');
        d.textContent = s;
        return d.innerHTML;
    }

    var METRIC_LABELS = {
        'ndcg@10': 'NDCG@10',
        'ndcg': 'NDCG',
        rmse: 'RMSE',
        mse: 'MSE',
        mae: 'MAE',
        auc: 'AUC',
        precision: '精确率',
        recall: '召回率'
    };

    var DETAIL_LABELS = {
        delta_pct: '环比变化 (%)',
        window: '统计窗口',
        zscore: 'Z 分数',
        ratio: '占比',
        note: '说明'
    };

    function friendlyMetricKey(k) {
        return METRIC_LABELS[k] || k;
    }

    function friendlyDetailKey(k) {
        return DETAIL_LABELS[k] || k;
    }

    function parseMaybeJson(val) {
        if (typeof val === 'string') {
            try {
                return JSON.parse(val);
            } catch (e) {
                return null;
            }
        }
        return val;
    }

    function metricsToHtml(obj) {
        obj = parseMaybeJson(obj);
        if (obj == null || (typeof obj === 'object' && Object.keys(obj).length === 0)) {
            return '<span class="ap-muted">暂无指标</span>';
        }
        if (typeof obj !== 'object') {
            return '<span class="ap-muted">' + esc(String(obj)) + '</span>';
        }
        return (
            '<div class="ap-metric-grid">' +
            Object.keys(obj).map(function (k) {
                return (
                    '<div class="ap-metric-item">' +
                    '<span class="ap-metric-label">' + esc(friendlyMetricKey(k)) + '</span>' +
                    '<span class="ap-metric-val">' + esc(String(obj[k])) + '</span>' +
                    '</div>'
                );
            }).join('') +
            '</div>'
        );
    }

    function detailToHtml(obj) {
        obj = parseMaybeJson(obj);
        if (obj == null || (typeof obj === 'object' && Object.keys(obj).length === 0)) {
            return '<span class="ap-muted">—</span>';
        }
        if (typeof obj !== 'object') {
            return '<span>' + esc(String(obj)) + '</span>';
        }
        return (
            '<ul class="ap-kv-list">' +
            Object.keys(obj).map(function (k) {
                return (
                    '<li><span class="k">' + esc(friendlyDetailKey(k)) + '</span>' +
                    '<span class="v">' + esc(String(obj[k])) + '</span></li>'
                );
            }).join('') +
            '</ul>'
        );
    }

    function reportSectionsHtml(contentJson) {
        contentJson = parseMaybeJson(contentJson) || contentJson;
        var sections = [];
        if (contentJson && typeof contentJson === 'object' && Array.isArray(contentJson.sections)) {
            sections = contentJson.sections;
        }
        if (!sections.length) {
            return '<span class="ap-muted">未设置章节</span>';
        }
        return sections.map(function (s) {
            return '<span class="ap-tag">' + esc(String(s)) + '</span>';
        }).join('');
    }

    function severityClass(sev) {
        var n = parseInt(sev, 10) || 1;
        if (n >= 3) return 'ap-severity s3';
        if (n >= 2) return 'ap-severity s2';
        return 'ap-severity s1';
    }

    function loadMining() {
        var errEl = document.getElementById('mining-error');
        var statsEl = document.getElementById('mining-stats');
        var chartEl = document.getElementById('mining-chart');
        errEl.hidden = true;
        errEl.textContent = '';

        fetch('/analystapi/mining/summary')
            .then(function (r) { return r.json(); })
            .then(function (res) {
                if (res.code !== 200) {
                    errEl.textContent = '摘要加载失败，请检查网络或稍后重试。';
                    errEl.hidden = false;
                    statsEl.innerHTML = '';
                    if (miningChart) {
                        miningChart.dispose();
                        miningChart = null;
                    }
                    return;
                }
                var d = res.data || {};
                var g = d.global || {};
                var total = g.total != null ? g.total : '—';
                var avg = g.avg_price != null ? Number(g.avg_price).toFixed(2) : '—';
                statsEl.innerHTML =
                    '<div class="ap-stat-card">' +
                    '<span class="label"><i class="fas fa-database"></i> 样本挂牌总量</span>' +
                    '<span class="value">' + esc(String(total)) + '<span class="unit">条</span></span>' +
                    '</div>' +
                    '<div class="ap-stat-card muted">' +
                    '<span class="label"><i class="fas fa-yen-sign"></i> 样本均价</span>' +
                    '<span class="value">' + esc(String(avg)) + '<span class="unit">万元</span></span>' +
                    '</div>';

                var regions = d.top_regions || [];
                var names = regions.map(function (r) { return r.name; });
                var counts = regions.map(function (r) { return r.count; });

                if (typeof echarts === 'undefined') {
                    chartEl.innerHTML = '<p class="ap-muted" style="padding:1rem">图表库未加载</p>';
                    return;
                }

                if (miningChart) {
                    miningChart.dispose();
                }
                miningChart = echarts.init(chartEl);
                var barColor = '#319795';
                try {
                    barColor = new echarts.graphic.LinearGradient(0, 0, 1, 0, [
                        { offset: 0, color: '#38b2ac' },
                        { offset: 1, color: '#319795' }
                    ]);
                } catch (e1) { /* 旧版 ECharts 略过渐变 */ }

                if (!names.length) {
                    miningChart.setOption({
                        title: {
                            text: '重点城市/区域挂牌量分布',
                            subtext: '暂无可用分布数据',
                            left: 'center',
                            top: '38%',
                            textStyle: { fontSize: 14, color: '#718096' },
                            subtextStyle: { color: '#a0aec0' }
                        }
                    });
                    return;
                }

                miningChart.setOption({
                    title: {
                        text: '重点城市/区域挂牌量分布',
                        left: 16,
                        top: 12,
                        textStyle: { fontSize: 14, color: '#2d3748' }
                    },
                    tooltip: {
                        trigger: 'axis',
                        axisPointer: { type: 'shadow' },
                        formatter: function (p) {
                            var x = p[0];
                            return x.name + '<br/>挂牌量：<b>' + x.value + '</b> 套';
                        }
                    },
                    grid: { left: 100, right: 32, top: 56, bottom: 24 },
                    xAxis: {
                        type: 'value',
                        name: '套数',
                        splitLine: { lineStyle: { type: 'dashed', color: '#e2e8f0' } }
                    },
                    yAxis: {
                        type: 'category',
                        data: names,
                        axisLabel: { color: '#4a5568' },
                        inverse: true
                    },
                    series: [{
                        type: 'bar',
                        data: counts,
                        barMaxWidth: 28,
                        itemStyle: {
                            color: barColor,
                            borderRadius: [0, 6, 6, 0]
                        },
                        label: {
                            show: true,
                            position: 'right',
                            color: '#4a5568',
                            fontSize: 11
                        }
                    }]
                });
            })
            .catch(function () {
                errEl.textContent = '网络异常，无法加载摘要。';
                errEl.hidden = false;
            });
    }

    function loadModels() {
        fetch('/analystapi/models')
            .then(function (r) { return r.json(); })
            .then(function (res) {
                if (res.code !== 200) return;
                var rows = (res.data || []).map(function (m) {
                    return (
                        '<tr><td>' + esc(m.name) + '</td><td>' + esc(m.version) + '</td><td>' + esc(m.status) +
                        '</td><td>' + metricsToHtml(m.metrics_json) + '</td><td>' + esc(m.updated_at) + '</td></tr>'
                    );
                }).join('');
                document.getElementById('model-list').innerHTML =
                    '<table><thead><tr><th>名称</th><th>版本</th><th>状态</th><th>评估指标</th><th>更新</th></tr></thead><tbody>' +
                    rows + '</tbody></table>';
            });
    }

    function loadReports() {
        fetch('/analystapi/reports')
            .then(function (r) { return r.json(); })
            .then(function (res) {
                if (res.code !== 200) return;
                var rows = (res.data || []).map(function (x) {
                    return (
                        '<tr data-rid="' + x.id + '"><td>' + esc(x.title) + '</td><td>' + esc(x.summary) +
                        '</td><td>' + reportSectionsHtml(x.content_json) + '</td><td>' +
                        (x.is_shared ? '<span class="ap-tag" style="background:#c6f6d5;border-color:#68d391">已分享</span>' : '<span class="ap-muted">未分享</span>') +
                        '</td><td>' + esc(x.created_at) + '</td><td><button type="button" class="js-share">切换分享</button></td></tr>'
                    );
                }).join('');
                document.getElementById('report-list').innerHTML =
                    '<table><thead><tr><th>标题</th><th>摘要</th><th>章节结构</th><th>分享</th><th>时间</th><th>操作</th></tr></thead><tbody>' +
                    rows + '</tbody></table>';
                document.querySelectorAll('#report-list .js-share').forEach(function (btn) {
                    btn.addEventListener('click', function () {
                        var tr = btn.closest('tr');
                        var rid = tr.getAttribute('data-rid');
                        fetch('/analystapi/reports/' + rid + '/share', {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({ shared: true })
                        }).then(function () { loadReports(); });
                    });
                });
            });
    }

    function loadAnomalies() {
        fetch('/analystapi/anomalies?only_open=1')
            .then(function (r) { return r.json(); })
            .then(function (res) {
                if (res.code !== 200) return;
                var rows = (res.data || []).map(function (a) {
                    var sev = '<span class="' + severityClass(a.severity) + '">' + esc(String(a.severity)) + '</span>';
                    return (
                        '<tr data-aid="' + a.id + '"><td>' + esc(a.city) + '</td><td>' + esc(a.district) +
                        '</td><td>' + esc(a.anomaly_type) + '</td><td>' + sev + '</td><td>' + esc(a.detected_at) +
                        '</td><td>' + detailToHtml(a.detail_json) + '</td><td><button type="button" class="js-ack">确认</button></td></tr>'
                    );
                }).join('');
                document.getElementById('anom-list').innerHTML =
                    '<table><thead><tr><th>城市</th><th>区</th><th>类型</th><th>级别</th><th>日期</th><th>详情</th><th></th></tr></thead><tbody>' +
                    (rows || '<tr><td colspan="7">暂无未处理项</td></tr>') + '</tbody></table>';
                document.querySelectorAll('#anom-list .js-ack').forEach(function (btn) {
                    btn.addEventListener('click', function () {
                        var tr = btn.closest('tr');
                        var aid = tr.getAttribute('data-aid');
                        fetch('/analystapi/anomalies/' + aid + '/ack', { method: 'POST' })
                            .then(function () { loadAnomalies(); });
                    });
                });
            });
    }

    function collectReportSections() {
        var sections = [];
        document.querySelectorAll('input[name="r-sec"]:checked').forEach(function (cb) {
            sections.push(cb.value);
        });
        var extra = document.getElementById('r-sec-extra').value.trim();
        if (extra) {
            extra.split(/[、,，;；\s]+/).forEach(function (s) {
                s = s.trim();
                if (s && sections.indexOf(s) === -1) {
                    sections.push(s);
                }
            });
        }
        return { sections: sections };
    }

    function collectMetricsFromForm() {
        var o = {};
        var ndcg = document.getElementById('metric-ndcg').value.trim();
        var rmse = document.getElementById('metric-rmse').value.trim();
        var mse = document.getElementById('metric-mse').value.trim();
        if (ndcg !== '') {
            o['ndcg@10'] = parseFloat(ndcg);
        }
        if (rmse !== '') {
            o.rmse = parseFloat(rmse);
        }
        if (mse !== '') {
            o.mse = parseFloat(mse);
        }
        return o;
    }

    document.addEventListener('DOMContentLoaded', function () {
        fetch('/user/checkLogin', { credentials: 'same-origin' })
            .then(function (r) { return r.json(); })
            .then(function (data) {
                if (data.code !== 200 || data.data.role_key !== 'analyst') {
                    alert('请使用分析师账号登录');
                    window.location.href = '/login';
                    return;
                }
                if (window.localStorage.getItem('userInfo')) {
                    try {
                        var u = JSON.parse(localStorage.getItem('userInfo'));
                        u.role_key = data.data.role_key;
                        localStorage.setItem('userInfo', JSON.stringify(u));
                    } catch (e) { /* ignore */ }
                }
                if (typeof window.updateNavbar === 'function') {
                    window.updateNavbar();
                }

                document.getElementById('btn-mining').addEventListener('click', loadMining);
                document.getElementById('btn-anom').addEventListener('click', loadAnomalies);

                document.getElementById('btn-model-save').addEventListener('click', function () {
                    var metrics = collectMetricsFromForm();
                    if (Object.keys(metrics).length === 0) {
                        alert('请至少填写一项评估指标');
                        return;
                    }
                    fetch('/analystapi/models', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            name: document.getElementById('m-name').value,
                            version: document.getElementById('m-ver').value,
                            status: document.getElementById('m-status').value,
                            metrics: metrics
                        })
                    }).then(function (r) { return r.json(); }).then(function (d) {
                        alert(d.msg || 'ok');
                        loadModels();
                    });
                });

                document.getElementById('btn-report').addEventListener('click', function () {
                    var content = collectReportSections();
                    if (!content.sections.length) {
                        alert('请至少勾选一个报告章节');
                        return;
                    }
                    fetch('/analystapi/reports', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            title: document.getElementById('r-title').value,
                            summary: document.getElementById('r-summary').value,
                            content: content
                        })
                    }).then(function (r) { return r.json(); }).then(function (d) {
                        alert(d.msg || 'ok');
                        loadReports();
                    });
                });

                window.addEventListener('resize', function () {
                    if (miningChart) {
                        miningChart.resize();
                    }
                });

                loadMining();
                loadModels();
                loadReports();
                loadAnomalies();
            });
    });
})();
