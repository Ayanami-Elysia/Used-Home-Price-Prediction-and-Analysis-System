var currentPage = 1, currentTotal = 0, currentLimit = 12;
var searchParams = {};
var cityIcons = {'三亚':'🏖️','南宁':'🌿','柳州':'🌉','海口':'🌊','广州':'🏙️','深圳':'🌆'};

document.addEventListener('DOMContentLoaded', function () {

    // 搜索按钮
    document.getElementById('searchBtn').addEventListener('click', function () {
        doSearch(1);
    });

    // 搜索Tab切换
    document.querySelectorAll('.search-tab').forEach(function (t) {
        t.addEventListener('click', function () {
            document.querySelectorAll('.search-tab').forEach(function (x) { x.classList.remove('active'); });
            t.classList.add('active');
        });
    });

    // 热门标签
    document.querySelectorAll('.hot-tag').forEach(function (el) {
        el.addEventListener('click', function () {
            quickSearch(el.getAttribute('data-city'));
        });
    });

    // 加载城市列表
    fetch('/house/cities').then(function (r) { return r.json(); }).then(function (res) {
        if (res.code !== 200) return;
        res.data.forEach(function (c) {
            var opt = document.createElement('option');
            opt.value = c; opt.text = c;
            document.getElementById('sCitySelect').appendChild(opt);
        });
        // 城市卡片
        var grid = document.getElementById('cityGrid');
        res.data.forEach(function (c) {
            var el = document.createElement('div');
            el.className = 'city-card';
            el.innerHTML = '<div class="city-icon">' + (cityIcons[c] || '🏠') + '</div>'
                + '<div class="city-name">' + c + '</div>'
                + '<div class="city-cnt" id="cnt_' + c + '">加载中...</div>';
            el.addEventListener('click', function () { quickSearch(c); });
            grid.appendChild(el);
        });
        // 获取统计
        fetch('/house/dashboard').then(function (r) { return r.json(); }).then(function (dr) {
            if (dr.code !== 200) return;
            document.getElementById('statAvg').textContent = dr.summary.avg_price;
            dr.city_stats.forEach(function (cs) {
                var el = document.getElementById('cnt_' + cs.city);
                if (el) el.textContent = cs.cnt + ' 套';
            });
        });
    });

});

function quickSearch(city) {
    document.getElementById('sCitySelect').value = city;
    doSearch(1);
}

function doSearch(page) {
    currentPage = page;
    var city       = document.getElementById('sCitySelect').value;
    var district   = document.getElementById('sDistrict').value.trim();
    var priceRange = document.getElementById('sPriceRange').value;
    var houseType  = document.getElementById('sHouseType').value;
    searchParams   = { city: city, district: district, priceRange: priceRange, houseType: houseType };
    var params     = {
        city: city, district: district, page: page, limit: currentLimit,
        priceMin: priceRange ? parseInt(priceRange.split(',')[0]) : null,
        priceMax: priceRange ? parseInt(priceRange.split(',')[1]) : null,
        houseType: houseType
    };
    fetch('/house/search', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(params)
    }).then(function (r) { return r.json(); }).then(function (res) {
        if (res.code !== 200) { alert(res.msg || '搜索失败'); return; }
        currentTotal = res.total;
        renderResults(res.data, res.total, page);
        document.getElementById('resultsSection').style.display = 'block';
        document.getElementById('featuresSection').style.display = 'none';
        document.getElementById('resultsSection').scrollIntoView({ behavior: 'smooth', block: 'start' });
    }).catch(function () { alert('请求失败'); });
}

function renderResults(data, total, page) {
    var title = searchParams.city || '全部城市';
    if (searchParams.district) title += ' · ' + searchParams.district;
    document.getElementById('resultsTitle').textContent = title + ' 搜索结果';
    document.getElementById('resultsCount').textContent = '共找到 ' + total + ' 套房源';
    var grid = document.getElementById('houseGrid');
    grid.innerHTML = '';
    if (!data.length) {
        grid.innerHTML = '<div class="no-result" style="grid-column:1/-1"><i class="fas fa-home"></i>暂无符合条件的房源</div>';
        document.getElementById('pagination').innerHTML = '';
        return;
    }
    data.forEach(function (h) {
        var imgHtml = h.img
            ? '<img src="' + h.img + '" onerror="this.style.display=\'none\'" alt="" referrerpolicy="no-referrer">'
            : '<i class="fas fa-building"></i>';
        var tags = [];
        if (h.houseType) tags.push(h.houseType);
        if (h.floor) tags.push(h.floor);
        if (h.orientation) tags.push(h.orientation);
        var tagsHtml = tags.map(function (t) { return '<span class="house-tag">' + t + '</span>'; }).join('');
        var card = document.createElement('div');
        card.className = 'house-card';
        card.innerHTML =
            '<div class="house-img">' + imgHtml + '</div>' +
            '<div class="house-body">' +
            '<div class="house-title" title="' + (h.property || '') + '">' + (h.property || '暂无标题') + '</div>' +
            '<div class="house-meta"><span><i class="fas fa-map-marker-alt"></i> ' + (h.city || '') + ' ' + (h.district || '') + '</span><span>' + (h.area || '') + '</span><span>' + (h.totalFloors || '') + '</span></div>' +
            '<div class="house-price"><span class="price">' + (h.price || '--') + '</span><span class="unit">万元</span>' +
            (h.unitPrice ? '<span class="unit-price">' + h.unitPrice + '</span>' : '') + '</div>' +
            '<div class="house-tags">' + tagsHtml + '</div>' +
            '</div>';
        if (h.link) {
            card.style.cursor = 'pointer';
            card.addEventListener('click', function () { window.open(h.link, '_blank'); });
        }
        grid.appendChild(card);
    });
    renderPagination(total, page);
}

function renderPagination(total, curr) {
    var pages = Math.ceil(total / currentLimit);
    var pg = document.getElementById('pagination');
    pg.innerHTML = '';
    if (pages <= 1) return;
    var start = Math.max(1, curr - 2), end = Math.min(pages, curr + 2);
    if (curr > 1) {
        var b = document.createElement('button');
        b.textContent = '上一页';
        b.addEventListener('click', function () { doSearch(curr - 1); });
        pg.appendChild(b);
    }
    for (var i = start; i <= end; i++) {
        var b = document.createElement('button');
        b.textContent = i;
        if (i === curr) b.classList.add('active');
        (function (p) { b.addEventListener('click', function () { doSearch(p); }); })(i);
        pg.appendChild(b);
    }
    if (curr < pages) {
        var b = document.createElement('button');
        b.textContent = '下一页';
        b.addEventListener('click', function () { doSearch(curr + 1); });
        pg.appendChild(b);
    }
}
