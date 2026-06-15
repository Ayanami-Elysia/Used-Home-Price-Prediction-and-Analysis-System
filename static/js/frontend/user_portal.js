(function () {
    'use strict';

    function cardHtml(h) {
        if (!h) return '';
        var img = h.img || '';
        var title = h.property || '未命名小区';
        var priceWan = h.price != null ? h.price : '--';
        return (
            '<div class="up-house-card" data-id="' + h.id + '">' +
            (img ? '<img src="' + img + '" alt="">' : '<div style="width:100%;height:140px;background:#e2e8f0"></div>') +
            '<div class="title">' + escapeHtml(title) + '</div>' +
            '<div class="meta">' +
            '<div>区域：' + escapeHtml(h.district || '') + '</div>' +
            '<div>楼层：' + escapeHtml(h.floor || '') + '</div>' +
            '<div>面积：' + escapeHtml(h.area || '') + '</div>' +
            '<div>房型：' + escapeHtml(h.houseType || '') + '</div>' +
            '</div>' +
            '<div class="price">价格: ¥' + priceWan + '万</div>' +
            '<div class="actions">' +
            '<button type="button" class="js-fav">收藏</button>' +
            '<button type="button" class="js-cmp">对比</button>' +
            '<button type="button" class="js-view">详情</button>' +
            '</div></div>'
        );
    }

    function escapeHtml(s) {
        if (!s) return '';
        var d = document.createElement('div');
        d.textContent = s;
        return d.innerHTML;
    }

    function renderHouses(container, list) {
        if (!container) return;
        container.innerHTML = (list || []).map(cardHtml).join('');
        container.querySelectorAll('.js-fav').forEach(function (btn, i) {
            btn.addEventListener('click', function () {
                var id = list[i].id;
                fetch('/userportal/favorites', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ house_id: id })
                }).then(function (r) { return r.json(); }).then(function (d) {
                    alert(d.msg || d.code);
                });
            });
        });
        container.querySelectorAll('.js-cmp').forEach(function (btn, i) {
            btn.addEventListener('click', function () {
                var id = list[i].id;
                fetch('/userportal/compare', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ house_id: id })
                }).then(function (r) { return r.json(); }).then(function (d) {
                    alert(d.msg || d.code);
                });
            });
        });
        container.querySelectorAll('.js-view').forEach(function (btn, i) {
            btn.addEventListener('click', function () {
                document.getElementById('detail-id').value = list[i].id;
                if (typeof window.userPortalGoTab === 'function') {
                    window.userPortalGoTab('panel-detail');
                }
                loadDetail();
            });
        });
    }

    function loadDetail() {
        var id = document.getElementById('detail-id').value;
        var d1 = document.getElementById('detail-d1').value;
        var d2 = document.getElementById('detail-d2').value;
        if (!id) {
            alert('请填写房源 ID');
            return;
        }
        var q = '?date_from=' + encodeURIComponent(d1 || '') + '&date_to=' + encodeURIComponent(d2 || '');
        fetch('/userportal/house_bundle/' + id + q)
            .then(function (r) { return r.json(); })
            .then(function (res) {
                if (res.code !== 200) {
                    alert(res.msg || '加载失败');
                    return;
                }
                var el = document.getElementById('detail-panel');
                var h = res.house;
                var hist = res.price_history || [];
                var fac = res.facilities || [];
                var histRows = hist.map(function (x) {
                    return '<tr><td>' + x.record_date + '</td><td>' + x.price + ' 万</td></tr>';
                }).join('');
                var facRows = fac.map(function (x) {
                    return '<tr><td>' + escapeHtml(x.type || '') + '</td><td>' + escapeHtml(x.name || '') +
                        '</td><td>' + (x.distance_m != null ? x.distance_m + ' m' : '') + '</td></tr>';
                }).join('');
                el.innerHTML =
                    '<p><strong>地址：</strong>' + escapeHtml(h.address || '') + '</p>' +
                    '<p><strong>当前挂牌价：</strong>' + h.price + ' 万 · 单价 ' + escapeHtml(h.unitPrice || '') + '</p>' +
                    '<h4>历史价格（已按日期筛选）</h4><table><thead><tr><th>日期</th><th>总价(万)</th></tr></thead><tbody>' +
                    (histRows || '<tr><td colspan="2">暂无历史记录，请先执行初始化 SQL 写入示例数据</td></tr>') +
                    '</tbody></table>' +
                    '<h4>周边配套</h4><table><thead><tr><th>类型</th><th>名称</th><th>距离</th></tr></thead><tbody>' +
                    (facRows || '<tr><td colspan="3">暂无配套数据</td></tr>') + '</tbody></table>';
                fetch('/userportal/behavior', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ action_type: 'view', house_id: parseInt(id, 10) })
                });
            });
    }

    function init() {
        fetch('/user/checkLogin', { credentials: 'same-origin' })
            .then(function (r) { return r.json(); })
            .then(function (data) {
                if (data.code !== 200) {
                    window.location.href = '/login';
                    return;
                }
                if (data.data && data.data.role_key === 'analyst') {
                    window.location.href = '/analyst';
                    return;
                }
                if (data.data && data.data.role_key && window.localStorage.getItem('userInfo')) {
                    try {
                        var u = JSON.parse(localStorage.getItem('userInfo'));
                        u.role_key = data.data.role_key;
                        localStorage.setItem('userInfo', JSON.stringify(u));
                    } catch (e) { /* ignore */ }
                }
                if (typeof window.updateNavbar === 'function') {
                    window.updateNavbar();
                }

                (function setupTabs() {
                    var tabs = document.querySelectorAll('.up-tab');
                    var panels = document.querySelectorAll('.up-tab-panel');
                    function activate(panelId) {
                        tabs.forEach(function (t) {
                            var on = t.getAttribute('data-panel') === panelId;
                            t.classList.toggle('active', on);
                            t.setAttribute('aria-selected', on ? 'true' : 'false');
                        });
                        panels.forEach(function (p) {
                            var on = p.id === panelId;
                            p.classList.toggle('active', on);
                            if (on) {
                                p.removeAttribute('hidden');
                            } else {
                                p.setAttribute('hidden', '');
                            }
                        });
                    }
                    tabs.forEach(function (tab) {
                        tab.addEventListener('click', function () {
                            activate(tab.getAttribute('data-panel'));
                        });
                    });
                    window.userPortalGoTab = activate;
                })();

                fetch('/userportal/preference')
                    .then(function (r) { return r.json(); })
                    .then(function (res) {
                        if (res.code === 200 && res.data) {
                            var p = res.data;
                            document.getElementById('pref-city').value = p.preferred_city || '';
                            document.getElementById('pref-district').value = p.preferred_district || '';
                            document.getElementById('pref-pmin').value = p.price_min_wan != null ? p.price_min_wan : '';
                            document.getElementById('pref-pmax').value = p.price_max_wan != null ? p.price_max_wan : '';
                            document.getElementById('pref-htype').value = p.house_type_pref || '';
                        }
                    });

                document.getElementById('btn-save-pref').addEventListener('click', function () {
                    var body = {
                        preferred_city: document.getElementById('pref-city').value.trim() || null,
                        preferred_district: document.getElementById('pref-district').value.trim() || null,
                        price_min_wan: document.getElementById('pref-pmin').value || null,
                        price_max_wan: document.getElementById('pref-pmax').value || null,
                        house_type_pref: document.getElementById('pref-htype').value.trim() || null
                    };
                    fetch('/userportal/preference', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(body)
                    }).then(function (r) { return r.json(); }).then(function (d) { alert(d.msg || '已保存'); });
                });

                document.getElementById('btn-search').addEventListener('click', function () {
                    var city = document.getElementById('q-city').value.trim();
                    var district = document.getElementById('q-district').value.trim();
                    var pmin = document.getElementById('q-pmin').value;
                    var pmax = document.getElementById('q-pmax').value;
                    var ht = document.getElementById('q-htype').value.trim();
                    fetch('/userportal/behavior', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ action_type: 'search', action_detail: district || city || 'all' })
                    });
                    fetch('/house/search', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            city: city,
                            district: district,
                            priceMin: pmin ? parseFloat(pmin) : null,
                            priceMax: pmax ? parseFloat(pmax) : null,
                            houseType: ht,
                            page: 1,
                            limit: 12
                        })
                    }).then(function (r) { return r.json(); }).then(function (res) {
                        if (res.code !== 200) {
                            alert('搜索失败');
                            return;
                        }
                        renderHouses(document.getElementById('search-results'), res.data);
                    });
                });

                document.getElementById('btn-rec').addEventListener('click', function () {
                    fetch('/userportal/recommend')
                        .then(function (r) { return r.json(); })
                        .then(function (res) {
                            if (res.code !== 200) return;
                            renderHouses(document.getElementById('rec-results'), res.data);
                        });
                });

                fetch('/userportal/viz_links')
                    .then(function (r) { return r.json(); })
                    .then(function (res) {
                        if (res.code !== 200) return;
                        var wrap = document.getElementById('viz-btns');
                        var m = res.data;
                        var labels = {
                            dashboard: '数据大盘',
                            price_factor: '价格因素',
                            house_analysis: '房屋分析',
                            predict: '价格预测',
                            property: '小区分析'
                        };
                        wrap.innerHTML = Object.keys(labels).map(function (k) {
                            return '<a href="' + m[k] + '">' + labels[k] + '</a>';
                        }).join('');
                    });

                document.getElementById('btn-detail').addEventListener('click', loadDetail);

                function refreshFav() {
                    fetch('/userportal/favorites')
                        .then(function (r) { return r.json(); })
                        .then(function (res) {
                            if (res.code === 200) {
                                renderHouses(document.getElementById('fav-list'), res.data);
                            }
                        });
                }
                function refreshCmp() {
                    fetch('/userportal/compare')
                        .then(function (r) { return r.json(); })
                        .then(function (res) {
                            if (res.code !== 200) return;
                            var list = res.data || [];
                            if (!list.length) {
                                document.getElementById('cmp-list').innerHTML = '<p>暂无对比房源</p>';
                                return;
                            }
                            var keys = ['property', 'district', 'price', 'area', 'houseType', 'floor', 'unitPrice'];
                            var head = '<tr><th>字段</th>' + list.map(function (h, i) {
                                return '<th>房源' + (i + 1) + '</th>';
                            }).join('') + '</tr>';
                            var rows = keys.map(function (key) {
                                var label = { property: '小区', district: '区域', price: '总价(万)', area: '面积',
                                    houseType: '房型', floor: '楼层', unitPrice: '单价' }[key];
                                return '<tr><td>' + label + '</td>' + list.map(function (h) {
                                    return '<td>' + escapeHtml(String(h[key] != null ? h[key] : '')) + '</td>';
                                }).join('') + '</tr>';
                            }).join('');
                            document.getElementById('cmp-list').innerHTML = '<table>' + head + rows + '</table>';
                        });
                }
                document.getElementById('btn-fav-refresh').addEventListener('click', refreshFav);
                document.getElementById('btn-cmp-refresh').addEventListener('click', refreshCmp);
                document.getElementById('btn-cmp-clear').addEventListener('click', function () {
                    fetch('/userportal/compare/clear', { method: 'POST' })
                        .then(function (r) { return r.json(); })
                        .then(function () { refreshCmp(); });
                });

                document.getElementById('btn-fb').addEventListener('click', function () {
                    var hid = document.getElementById('fb-hid').value;
                    fetch('/userportal/feedback', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            house_id: hid ? parseInt(hid, 10) : null,
                            rating: parseInt(document.getElementById('fb-rating').value, 10),
                            comment: document.getElementById('fb-text').value,
                            source_type: 'recommend'
                        })
                    }).then(function (r) { return r.json(); }).then(function (d) {
                        alert(d.msg || '已提交');
                        loadFb();
                    });
                });

                function loadFb() {
                    fetch('/userportal/feedback')
                        .then(function (r) { return r.json(); })
                        .then(function (res) {
                            if (res.code !== 200) return;
                            document.getElementById('fb-list').innerHTML = (res.data || []).map(function (x) {
                                return '<li>[' + x.created_at + '] 评分' + x.rating + ' · ' + escapeHtml(x.comment || '') + '</li>';
                            }).join('') || '<li>暂无记录</li>';
                        });
                }

                document.getElementById('btn-decision').addEventListener('click', function () {
                    fetch('/userportal/decision_hint')
                        .then(function (r) { return r.json(); })
                        .then(function (res) {
                            if (res.code !== 200) return;
                            document.getElementById('decision-list').innerHTML = (res.data.hints || []).map(function (t) {
                                return '<li>' + escapeHtml(t) + '</li>';
                            }).join('');
                        });
                });

                loadFb();
            });
    }

    document.addEventListener('DOMContentLoaded', init);
})();
