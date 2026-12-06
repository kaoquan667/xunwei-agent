"""本地知识库：城市画像 + 探店清单 + 交通测算。

说明：本文件是「演示数据集」，用于让整条链路可以在零外部 API 的情况下跑通。
      - 城市、菜系、招牌菜、美食街属于公开常识；
      - 餐厅名、评分、人均消费为模拟数据，不代表真实商家；
      - 里程为约数，票价/时长按里程公式估算，不构成任何购票依据。
真实生产环境应替换为美团/大众点评/12306 等接口，Agent 代码无需改动。
"""

from __future__ import annotations

from ..schemas import CityProfile, Eatery

# ━━━━━━━━━━━━━━━━━━ 城市画像 ━━━━━━━━━━━━━━━━━━

CITIES: list[CityProfile] = [
    CityProfile(
        city="成都",
        province="四川",
        cuisine_tags=["川菜", "小吃", "火锅"],
        signature_dishes=["麻婆豆腐", "回锅肉", "担担面", "钵钵鸡", "龙抄手"],
        food_streets=["宽窄巷子", "锦里", "玉林路", "建设路"],
        spice_index=9.0,
        meal_cost_index=55.0,
        best_months=[3, 4, 5, 9, 10, 11],
        highlight="一天三顿可以不带重样，辣度可调，适合新手入门川味",
    ),
    CityProfile(
        city="重庆",
        province="重庆",
        cuisine_tags=["川菜", "火锅", "小吃"],
        signature_dishes=["毛肚火锅", "重庆小面", "酸辣粉", "毛血旺", "山城小汤圆"],
        food_streets=["洪崖洞", "解放碑", "九街", "磁器口"],
        spice_index=10.0,
        meal_cost_index=50.0,
        best_months=[3, 4, 5, 9, 10, 11],
        highlight="麻辣浓度全国天花板，夜景配夜宵",
    ),
    CityProfile(
        city="西安",
        province="陕西",
        cuisine_tags=["陕菜", "面食", "小吃"],
        signature_dishes=["肉夹馍", "羊肉泡馍", "biangbiang面", "凉皮", "葫芦鸡"],
        food_streets=["回民街", "永兴坊", "洒金桥", "小寨"],
        spice_index=5.0,
        meal_cost_index=45.0,
        best_months=[4, 5, 9, 10, 11],
        highlight="碳水爱好者的天堂，面食种类多到吃不完",
    ),
    CityProfile(
        city="长沙",
        province="湖南",
        cuisine_tags=["湘菜", "小吃"],
        signature_dishes=["剁椒鱼头", "口味虾", "臭豆腐", "米粉", "糖油粑粑"],
        food_streets=["坡子街", "太平街", "四方坪", "文和友"],
        spice_index=8.0,
        meal_cost_index=48.0,
        best_months=[3, 4, 5, 9, 10, 11],
        highlight="夜宵文化发达，辣得直接，价格友好",
    ),
    CityProfile(
        city="广州",
        province="广东",
        cuisine_tags=["粤菜", "早茶", "烧腊"],
        signature_dishes=["虾饺", "烧鹅", "肠粉", "煲仔饭", "艇仔粥"],
        food_streets=["上下九", "西关", "北京路", "天河城"],
        spice_index=2.0,
        meal_cost_index=70.0,
        best_months=[10, 11, 12, 1, 2, 3],
        highlight="早茶一坐一上午，清淡但不寡淡",
    ),
    CityProfile(
        city="潮州",
        province="广东",
        cuisine_tags=["粤菜", "潮汕菜", "小吃"],
        signature_dishes=["牛肉丸", "卤鹅", "粿条", "蚝烙", "鸭母捻"],
        food_streets=["牌坊街", "西马路", "开元寺周边"],
        spice_index=1.0,
        meal_cost_index=58.0,
        best_months=[10, 11, 12, 1, 2, 3],
        highlight="小城密度极高的美食样本，一顿能吃五家",
    ),
    CityProfile(
        city="上海",
        province="上海",
        cuisine_tags=["本帮菜", "小吃", "点心"],
        signature_dishes=["生煎", "小笼包", "红烧肉", "葱油拌面", "蟹壳黄"],
        food_streets=["云南南路", "黄河路", "城隍庙", "进贤路"],
        spice_index=2.0,
        meal_cost_index=85.0,
        best_months=[3, 4, 5, 10, 11],
        highlight="本帮浓油赤酱，老字号密度高",
    ),
    CityProfile(
        city="北京",
        province="北京",
        cuisine_tags=["京菜", "小吃", "涮肉"],
        signature_dishes=["北京烤鸭", "炸酱面", "卤煮", "铜锅涮肉", "豌豆黄"],
        food_streets=["前门大街", "簋街", "牛街", "南锣鼓巷"],
        spice_index=2.0,
        meal_cost_index=80.0,
        best_months=[4, 5, 9, 10],
        highlight="宫廷菜与市井小吃并存，涮肉最适合冬天",
    ),
    CityProfile(
        city="武汉",
        province="湖北",
        cuisine_tags=["鄂菜", "小吃", "面食"],
        signature_dishes=["热干面", "三鲜豆皮", "精武鸭脖", "糊汤粉", "面窝"],
        food_streets=["户部巷", "吉庆街", "粮道街"],
        spice_index=4.0,
        meal_cost_index=40.0,
        best_months=[3, 4, 5, 9, 10, 11],
        highlight="过早（吃早餐）文化极强，早餐就能吃出仪式感",
    ),
    CityProfile(
        city="南京",
        province="江苏",
        cuisine_tags=["苏菜", "小吃", "鸭馔"],
        signature_dishes=["盐水鸭", "鸭血粉丝汤", "小笼包", "皮肚面", "梅花糕"],
        food_streets=["夫子庙", "老门东", "狮子桥"],
        spice_index=2.0,
        meal_cost_index=55.0,
        best_months=[3, 4, 5, 10, 11],
        highlight="无鸭不成席，甜咸平衡得刚好",
    ),
]

CITY_INDEX: dict[str, CityProfile] = {c.city: c for c in CITIES}


# ━━━━━━━━━━━━━━━━━━ 探店清单（模拟数据）━━━━━━━━━━━━━━━━━━

EATERIES: dict[str, list[Eatery]] = {
    "成都": [
        Eatery(name="巷子口钵钵鸡", category="小吃", street="宽窄巷子", signature=["红油钵钵鸡", "藤椒鸡片"], avg_price=35, rating=8.8, spice=8.0, tags=["小吃", "川菜", "冷锅"]),
        Eatery(name="老灶房川菜馆", category="正餐", street="玉林路", signature=["回锅肉", "麻婆豆腐", "水煮鱼"], avg_price=68, rating=9.0, spice=8.5, tags=["川菜", "家常菜"]),
        Eatery(name="奎星楼担担面", category="早餐", street="奎星楼街", signature=["担担面", "龙抄手"], avg_price=18, rating=8.5, spice=6.0, tags=["面食", "小吃"]),
        Eatery(name="建设路烤脑花", category="夜宵", street="建设路", signature=["烤脑花", "烤兔头", "冰粉"], avg_price=45, rating=8.2, spice=9.0, tags=["夜宵", "小吃"]),
        Eatery(name="锦里三大炮", category="甜品", street="锦里", signature=["三大炮", "红糖糍粑", "冰粉"], avg_price=20, rating=8.0, spice=0.5, tags=["甜品", "小吃"]),
        Eatery(name="玉林串串香", category="正餐", street="玉林路", signature=["牛肉串串", "莴笋尖", "脑花"], avg_price=75, rating=8.9, spice=9.5, tags=["火锅", "川菜"]),
        Eatery(name="小谭豆花", category="早餐", street="小谭豆花", signature=["豆花", "叶儿粑"], avg_price=15, rating=8.3, spice=5.0, tags=["小吃", "早餐"]),
    ],
    "重庆": [
        Eatery(name="洪崖洞老火锅", category="正餐", street="洪崖洞", signature=["鲜毛肚", "鸭肠", "酥肉"], avg_price=95, rating=8.7, spice=10.0, tags=["火锅", "川菜"]),
        Eatery(name="解放碑小面馆", category="早餐", street="解放碑", signature=["重庆小面", "豌杂面"], avg_price=14, rating=8.9, spice=8.0, tags=["面食", "小吃"]),
        Eatery(name="磁器口酸辣粉", category="小吃", street="磁器口", signature=["酸辣粉", "陈麻花"], avg_price=16, rating=8.4, spice=8.5, tags=["小吃"]),
        Eatery(name="九街烤鱼", category="夜宵", street="九街", signature=["万州烤鱼", "啤酒鸭"], avg_price=80, rating=8.6, spice=9.0, tags=["夜宵", "川菜"]),
        Eatery(name="山城小汤圆", category="甜品", street="较场口", signature=["山城小汤圆", "油茶"], avg_price=12, rating=8.1, spice=0.0, tags=["甜品", "小吃"]),
        Eatery(name="较场口毛血旺", category="正餐", street="较场口", signature=["毛血旺", "辣子鸡"], avg_price=62, rating=8.5, spice=9.5, tags=["川菜"]),
        Eatery(name="朝天门豆花饭", category="早餐", street="朝天门", signature=["豆花饭", "烧白"], avg_price=18, rating=8.2, spice=6.5, tags=["家常菜", "早餐"]),
    ],
    "西安": [
        Eatery(name="回民街腊汁肉夹馍", category="小吃", street="回民街", signature=["腊汁肉夹馍", "冰峰"], avg_price=18, rating=8.8, spice=3.0, tags=["小吃", "面食"]),
        Eatery(name="洒金桥羊肉泡馍", category="正餐", street="洒金桥", signature=["羊肉泡馍", "糖蒜"], avg_price=45, rating=9.0, spice=4.0, tags=["陕菜", "面食"]),
        Eatery(name="永兴坊biangbiang面", category="正餐", street="永兴坊", signature=["biangbiang面", "油泼面"], avg_price=35, rating=8.6, spice=5.5, tags=["面食", "陕菜"]),
        Eatery(name="小寨凉皮铺", category="小吃", street="小寨", signature=["麻酱凉皮", "肉夹馍"], avg_price=15, rating=8.3, spice=4.5, tags=["小吃"]),
        Eatery(name="老孙家葫芦头", category="早餐", street="碑林", signature=["葫芦头泡馍", "梆梆肉"], avg_price=38, rating=8.4, spice=5.0, tags=["陕菜", "早餐"]),
        Eatery(name="回坊柿子饼", category="甜品", street="回民街", signature=["黄桂柿子饼", "甑糕"], avg_price=12, rating=8.0, spice=0.0, tags=["甜品", "小吃"]),
        Eatery(name="大皮院羊肉串", category="夜宵", street="大皮院", signature=["烤羊肉串", "烤腰子"], avg_price=50, rating=8.5, spice=5.5, tags=["夜宵", "烧烤"]),
    ],
    "长沙": [
        Eatery(name="坡子街臭豆腐", category="小吃", street="坡子街", signature=["黑色臭豆腐", "糖油粑粑"], avg_price=15, rating=8.7, spice=6.0, tags=["小吃"]),
        Eatery(name="太平街口味虾", category="夜宵", street="太平街", signature=["口味虾", "口味蟹"], avg_price=98, rating=8.9, spice=8.5, tags=["夜宵", "湘菜"]),
        Eatery(name="四方坪米粉店", category="早餐", street="四方坪", signature=["牛肉米粉", "酸豆角米粉"], avg_price=12, rating=8.8, spice=7.0, tags=["面食", "早餐"]),
        Eatery(name="老长沙剁椒鱼头", category="正餐", street="五一路", signature=["剁椒鱼头", "小炒黄牛肉"], avg_price=72, rating=8.8, spice=8.0, tags=["湘菜"]),
        Eatery(name="文和友大香肠", category="小吃", street="文和友", signature=["大香肠", "炸炸炸"], avg_price=22, rating=8.2, spice=6.5, tags=["小吃", "烧烤"]),
        Eatery(name="南门口糖油粑粑", category="甜品", street="南门口", signature=["糖油粑粑", "甜酒冲蛋"], avg_price=10, rating=8.1, spice=0.0, tags=["甜品", "小吃"]),
        Eatery(name="湘江边小龙虾", category="夜宵", street="湘江中路", signature=["油焖大虾", "蒜蓉虾"], avg_price=105, rating=8.6, spice=9.0, tags=["夜宵"]),
    ],
    "广州": [
        Eatery(name="西关早茶楼", category="早餐", street="西关", signature=["虾饺", "干蒸烧卖", "凤爪"], avg_price=65, rating=9.1, spice=0.5, tags=["早茶", "粤菜"]),
        Eatery(name="上下九烧鹅店", category="正餐", street="上下九", signature=["烧鹅", "蜜汁叉烧"], avg_price=78, rating=8.8, spice=0.5, tags=["粤菜", "烧腊"]),
        Eatery(name="北京路肠粉铺", category="早餐", street="北京路", signature=["布拉肠", "艇仔粥"], avg_price=22, rating=8.5, spice=1.0, tags=["小吃", "粤菜"]),
        Eatery(name="文明路煲仔饭", category="正餐", street="文明路", signature=["腊味煲仔饭", "黄鳝饭"], avg_price=48, rating=8.7, spice=1.0, tags=["粤菜"]),
        Eatery(name="天河双皮奶", category="甜品", street="天河城", signature=["双皮奶", "姜撞奶"], avg_price=25, rating=8.6, spice=0.0, tags=["甜品"]),
        Eatery(name="沿江路夜宵档", category="夜宵", street="沿江路", signature=["炒牛河", "生滚粥"], avg_price=52, rating=8.4, spice=1.5, tags=["夜宵", "粤菜"]),
        Eatery(name="荔湾濑粉店", category="小吃", street="荔湾", signature=["濑粉", "咸煎饼"], avg_price=18, rating=8.3, spice=0.5, tags=["小吃"]),
    ],
    "潮州": [
        Eatery(name="牌坊街牛肉丸", category="小吃", street="牌坊街", signature=["手打牛肉丸", "牛肉粿条"], avg_price=32, rating=9.0, spice=0.5, tags=["潮汕菜", "小吃"]),
        Eatery(name="西马路卤鹅", category="正餐", street="西马路", signature=["卤鹅拼盘", "鹅肝"], avg_price=68, rating=9.2, spice=0.5, tags=["潮汕菜"]),
        Eatery(name="开元寺蚝烙", category="小吃", street="开元寺周边", signature=["蚝烙", "炒糕粿"], avg_price=28, rating=8.7, spice=1.0, tags=["潮汕菜", "小吃"]),
        Eatery(name="老城粿条汤", category="早餐", street="太平路", signature=["粿条汤", "猪杂汤"], avg_price=18, rating=8.8, spice=1.0, tags=["潮汕菜", "早餐"]),
        Eatery(name="工夫茶铺", category="甜品", street="牌坊街", signature=["单丛茶", "鸭母捻"], avg_price=20, rating=8.4, spice=0.0, tags=["甜品", "茶"]),
        Eatery(name="韩江边鱼生店", category="夜宵", street="韩江边", signature=["潮州鱼生", "生腌"], avg_price=85, rating=8.6, spice=1.5, tags=["夜宵", "潮汕菜"]),
        Eatery(name="巷内春卷摊", category="小吃", street="义井巷", signature=["潮州春卷", "笋粿"], avg_price=12, rating=8.2, spice=0.5, tags=["小吃"]),
    ],
    "上海": [
        Eatery(name="云南南路生煎", category="早餐", street="云南南路", signature=["生煎馒头", "咖喱牛肉汤"], avg_price=28, rating=8.9, spice=0.5, tags=["小吃", "本帮菜"]),
        Eatery(name="黄河路小笼馆", category="早餐", street="黄河路", signature=["蟹粉小笼", "小馄饨"], avg_price=45, rating=8.8, spice=0.5, tags=["点心"]),
        Eatery(name="进贤路本帮菜", category="正餐", street="进贤路", signature=["红烧肉", "油爆虾", "草头圈子"], avg_price=110, rating=9.0, spice=0.5, tags=["本帮菜"]),
        Eatery(name="城隍庙蟹壳黄", category="小吃", street="城隍庙", signature=["蟹壳黄", "南翔小笼"], avg_price=35, rating=8.2, spice=0.0, tags=["小吃"]),
        Eatery(name="老弄堂葱油拌面", category="小吃", street="愚园路", signature=["葱油拌面", "辣肉面"], avg_price=25, rating=8.5, spice=1.5, tags=["面食", "小吃"]),
        Eatery(name="南京西路排骨年糕", category="小吃", street="南京西路", signature=["排骨年糕", "油墩子"], avg_price=22, rating=8.1, spice=0.5, tags=["小吃"]),
        Eatery(name="寿宁路夜宵街", category="夜宵", street="寿宁路", signature=["小龙虾", "烧烤"], avg_price=95, rating=8.3, spice=5.0, tags=["夜宵"]),
    ],
    "北京": [
        Eatery(name="前门烤鸭店", category="正餐", street="前门大街", signature=["挂炉烤鸭", "芥末鸭掌"], avg_price=168, rating=9.0, spice=0.5, tags=["京菜"]),
        Eatery(name="胡同炸酱面", category="早餐", street="南锣鼓巷", signature=["老北京炸酱面", "炒肝"], avg_price=32, rating=8.4, spice=1.0, tags=["面食", "京菜"]),
        Eatery(name="牛街卤煮", category="小吃", street="牛街", signature=["卤煮火烧", "爆肚"], avg_price=38, rating=8.3, spice=2.5, tags=["小吃", "京菜"]),
        Eatery(name="簋街小龙虾", category="夜宵", street="簋街", signature=["麻辣小龙虾", "馋嘴蛙"], avg_price=120, rating=8.6, spice=7.5, tags=["夜宵"]),
        Eatery(name="护国寺豆汁店", category="早餐", street="护国寺", signature=["豆汁焦圈", "面茶"], avg_price=18, rating=7.8, spice=0.0, tags=["小吃", "早餐"]),
        Eatery(name="铜锅涮肉", category="正餐", street="和平里", signature=["手切鲜羊肉", "麻酱烧饼"], avg_price=135, rating=9.0, spice=1.5, tags=["涮肉", "京菜"]),
        Eatery(name="稻香村点心铺", category="甜品", street="东直门", signature=["豌豆黄", "驴打滚"], avg_price=25, rating=8.2, spice=0.0, tags=["甜品"]),
    ],
    "武汉": [
        Eatery(name="户部巷热干面", category="早餐", street="户部巷", signature=["热干面", "蛋酒"], avg_price=12, rating=8.9, spice=3.0, tags=["面食", "早餐"]),
        Eatery(name="粮道街豆皮", category="早餐", street="粮道街", signature=["三鲜豆皮", "糊汤粉"], avg_price=15, rating=8.8, spice=3.5, tags=["小吃", "早餐"]),
        Eatery(name="吉庆街鸭脖", category="夜宵", street="吉庆街", signature=["精武鸭脖", "鸭锁骨"], avg_price=40, rating=8.5, spice=6.0, tags=["夜宵", "小吃"]),
        Eatery(name="武昌鱼馆", category="正餐", street="司门口", signature=["清蒸武昌鱼", "藕汤"], avg_price=62, rating=8.4, spice=3.0, tags=["鄂菜"]),
        Eatery(name="汉口面窝摊", category="小吃", street="汉口", signature=["面窝", "糯米鸡"], avg_price=8, rating=8.1, spice=1.0, tags=["小吃"]),
        Eatery(name="青山排骨藕汤", category="正餐", street="青山", signature=["排骨藕汤", "粉蒸肉"], avg_price=55, rating=8.6, spice=2.0, tags=["鄂菜"]),
        Eatery(name="江汉路糊米酒", category="甜品", street="江汉路", signature=["糊米酒", "绿豆糕"], avg_price=10, rating=8.0, spice=0.0, tags=["甜品"]),
    ],
    "南京": [
        Eatery(name="夫子庙盐水鸭", category="正餐", street="夫子庙", signature=["盐水鸭", "鸭四件"], avg_price=58, rating=8.8, spice=0.5, tags=["苏菜", "鸭馔"]),
        Eatery(name="老门东鸭血粉丝", category="小吃", street="老门东", signature=["鸭血粉丝汤", "锅巴"], avg_price=25, rating=8.9, spice=2.0, tags=["小吃", "鸭馔"]),
        Eatery(name="狮子桥小笼包", category="早餐", street="狮子桥", signature=["鸡汁汤包", "小笼包"], avg_price=28, rating=8.6, spice=0.5, tags=["点心", "早餐"]),
        Eatery(name="评事街皮肚面", category="早餐", street="评事街", signature=["皮肚面", "大肉面"], avg_price=20, rating=8.5, spice=2.5, tags=["面食", "早餐"]),
        Eatery(name="新街口梅花糕", category="甜品", street="新街口", signature=["梅花糕", "桂花糖芋苗"], avg_price=15, rating=8.2, spice=0.0, tags=["甜品"]),
        Eatery(name="南湖龙虾馆", category="夜宵", street="南湖", signature=["十三香龙虾", "蒜泥龙虾"], avg_price=88, rating=8.5, spice=5.5, tags=["夜宵"]),
        Eatery(name="朝天宫糖粥藕", category="小吃", street="朝天宫", signature=["糖粥藕", "五香蛋"], avg_price=12, rating=8.0, spice=0.0, tags=["小吃"]),
    ],
}

# 第二批：每个城市再补 3 家。
# 原因很现实——4 天 3 顿 = 12 顿，一个城市只有 7 家店必然重复。
# 池子够大，「不重复」这条约束才有意义。
_MORE_EATERIES: dict[str, list[Eatery]] = {
    "成都": [
        Eatery(name="军屯锅盔摊", category="早餐", street="文殊院", signature=["军屯锅盔", "豆浆"], avg_price=12, rating=8.4, spice=3.0, tags=["小吃", "早餐"]),
        Eatery(name="老妈蹄花", category="正餐", street="青羊宫", signature=["雪豆蹄花", "蘸水"], avg_price=55, rating=8.7, spice=4.5, tags=["川菜", "汤"]),
        Eatery(name="蛋烘糕小车", category="小吃", street="春熙路", signature=["蛋烘糕", "糖油果子"], avg_price=10, rating=8.2, spice=0.5, tags=["小吃", "甜品"]),
    ],
    "重庆": [
        Eatery(name="较场口糯米团", category="早餐", street="较场口", signature=["糯米团", "油茶"], avg_price=9, rating=8.3, spice=2.0, tags=["早餐", "小吃"]),
        Eatery(name="南山江湖菜", category="正餐", street="南山", signature=["辣子肥肠", "泉水鸡"], avg_price=72, rating=8.6, spice=9.0, tags=["川菜"]),
        Eatery(name="凉虾摊", category="小吃", street="较场口", signature=["凉虾", "冰粉"], avg_price=8, rating=8.1, spice=0.0, tags=["甜品", "小吃"]),
    ],
    "西安": [
        Eatery(name="回坊胡辣汤", category="早餐", street="大皮院", signature=["肉丸胡辣汤", "坨坨馍"], avg_price=15, rating=8.6, spice=4.0, tags=["早餐", "陕菜"]),
        Eatery(name="水盆羊肉馆", category="正餐", street="洒金桥", signature=["水盆羊肉", "月牙饼"], avg_price=42, rating=8.9, spice=3.0, tags=["陕菜", "汤"]),
        Eatery(name="甑糕推车", category="小吃", street="回民街", signature=["甑糕", "镜糕"], avg_price=10, rating=8.2, spice=0.0, tags=["甜品", "小吃"]),
    ],
    "长沙": [
        Eatery(name="葱油粑粑摊", category="小吃", street="坡子街", signature=["葱油粑粑", "糖饺子"], avg_price=8, rating=8.3, spice=0.5, tags=["小吃", "早餐"]),
        Eatery(name="湘江边湘菜馆", category="正餐", street="湘江中路", signature=["小炒肉", "农家一碗香"], avg_price=66, rating=8.7, spice=8.0, tags=["湘菜"]),
        Eatery(name="刮凉粉推车", category="小吃", street="太平街", signature=["刮凉粉", "糖油粑粑"], avg_price=9, rating=8.1, spice=5.5, tags=["小吃"]),
    ],
    "广州": [
        Eatery(name="西关及第粥", category="早餐", street="西关", signature=["及第粥", "油条"], avg_price=25, rating=8.7, spice=0.5, tags=["早餐", "粤菜"]),
        Eatery(name="顺德菜馆", category="正餐", street="天河", signature=["清蒸鱼", "桑拿鸡"], avg_price=88, rating=8.9, spice=0.5, tags=["粤菜"]),
        Eatery(name="文明路糖水铺", category="甜品", street="文明路", signature=["杨枝甘露", "红豆沙"], avg_price=18, rating=8.5, spice=0.0, tags=["甜品"]),
    ],
    "潮州": [
        Eatery(name="老城白粥杂咸", category="早餐", street="太平路", signature=["白粥", "杂咸拼盘"], avg_price=15, rating=8.6, spice=0.5, tags=["早餐", "潮汕菜"]),
        Eatery(name="西马路打冷", category="正餐", street="西马路", signature=["卤水拼盘", "鱼饭"], avg_price=75, rating=8.9, spice=0.5, tags=["潮汕菜"]),
        Eatery(name="无米粿小摊", category="小吃", street="义井巷", signature=["无米粿", "菜头粿"], avg_price=12, rating=8.3, spice=0.5, tags=["小吃"]),
    ],
    "上海": [
        Eatery(name="四大金刚早餐铺", category="早餐", street="愚园路", signature=["大饼油条", "咸豆浆"], avg_price=20, rating=8.6, spice=0.5, tags=["早餐", "小吃"]),
        Eatery(name="本帮面馆", category="正餐", street="进贤路", signature=["辣肉面", "焖肉面"], avg_price=55, rating=8.8, spice=1.5, tags=["本帮菜", "面食"]),
        Eatery(name="酒酿圆子铺", category="甜品", street="城隍庙", signature=["酒酿圆子", "桂花糖藕"], avg_price=18, rating=8.3, spice=0.0, tags=["甜品"]),
    ],
    "北京": [
        Eatery(name="胡同煎饼摊", category="早餐", street="南锣鼓巷", signature=["煎饼果子", "豆汁"], avg_price=12, rating=8.2, spice=1.0, tags=["早餐", "小吃"]),
        Eatery(name="京味小馆", category="正餐", street="前门大街", signature=["京酱肉丝", "干炸丸子"], avg_price=85, rating=8.7, spice=1.0, tags=["京菜"]),
        Eatery(name="糖火烧铺", category="小吃", street="牛街", signature=["糖火烧", "艾窝窝"], avg_price=10, rating=8.3, spice=0.0, tags=["小吃", "甜品"]),
    ],
    "武汉": [
        Eatery(name="户部巷糊汤粉", category="早餐", street="户部巷", signature=["糊汤粉", "油条"], avg_price=10, rating=8.5, spice=3.5, tags=["早餐", "小吃"]),
        Eatery(name="洪山菜薹馆", category="正餐", street="洪山", signature=["菜薹炒腊肉", "藕夹"], avg_price=58, rating=8.6, spice=2.5, tags=["鄂菜"]),
        Eatery(name="糯米包油条摊", category="小吃", street="粮道街", signature=["糯米包油条", "蛋酒"], avg_price=8, rating=8.2, spice=0.5, tags=["小吃", "早餐"]),
    ],
    "南京": [
        Eatery(name="蒸饭包油条", category="早餐", street="评事街", signature=["蒸饭包油条", "豆浆"], avg_price=12, rating=8.4, spice=0.5, tags=["早餐", "小吃"]),
        Eatery(name="金陵烤鸭店", category="正餐", street="新街口", signature=["金陵烤鸭", "鸭油烧饼"], avg_price=65, rating=8.8, spice=0.5, tags=["苏菜", "鸭馔"]),
        Eatery(name="状元豆小摊", category="小吃", street="夫子庙", signature=["状元豆", "五香蛋"], avg_price=8, rating=8.0, spice=1.0, tags=["小吃"]),
    ],
}

for _city, _items in _MORE_EATERIES.items():
    EATERIES.setdefault(_city, []).extend(_items)


DEFAULT_EATERIES = EATERIES["成都"]


# ━━━━━━━━━━━━━━━━━━ 住宿模板（模拟数据）━━━━━━━━━━━━━━━━━━

STAY_TEMPLATES = [
    {"suffix": "美食街青旅", "base": 95, "rating": 7.8, "walk": 6, "tags": ["青旅", "床位"]},
    {"suffix": "街区快捷酒店", "base": 220, "rating": 8.2, "walk": 9, "tags": ["连锁", "干净"]},
    {"suffix": "老城精品民宿", "base": 380, "rating": 8.9, "walk": 4, "tags": ["民宿", "有设计感"]},
    {"suffix": "中心商务酒店", "base": 480, "rating": 8.7, "walk": 12, "tags": ["商务", "近地铁"]},
    {"suffix": "江景度假酒店", "base": 760, "rating": 9.2, "walk": 18, "tags": ["度假", "景观房"]},
]

TIER_STAY_MULT = {
    "economy": 0.7,
    "comfort": 1.0,
    "premium": 1.7,
}


# ━━━━━━━━━━━━━━━━━━ 城市间里程（约数，公里）━━━━━━━━━━━━━━━━━━

_RAW_DISTANCE = {
    ("北京", "上海"): 1318, ("北京", "广州"): 2298, ("北京", "成都"): 1860,
    ("北京", "重庆"): 1750, ("北京", "西安"): 1216, ("北京", "长沙"): 1590,
    ("北京", "武汉"): 1229, ("北京", "南京"): 1023, ("北京", "潮州"): 2200,
    ("上海", "广州"): 1800, ("上海", "成都"): 2000, ("上海", "重庆"): 1700,
    ("上海", "西安"): 1500, ("上海", "长沙"): 1080, ("上海", "武汉"): 830,
    ("上海", "南京"): 300, ("上海", "潮州"): 1300,
    ("广州", "成都"): 1600, ("广州", "重庆"): 1300, ("广州", "西安"): 1700,
    ("广州", "长沙"): 700, ("广州", "武汉"): 1080, ("广州", "南京"): 1500,
    ("广州", "潮州"): 400,
    ("成都", "重庆"): 300, ("成都", "西安"): 700, ("成都", "长沙"): 1200,
    ("成都", "武汉"): 1100, ("成都", "南京"): 1700, ("成都", "潮州"): 1900,
    ("重庆", "西安"): 700, ("重庆", "长沙"): 900, ("重庆", "武汉"): 900,
    ("重庆", "南京"): 1300, ("重庆", "潮州"): 1600,
    ("西安", "长沙"): 1200, ("西安", "武汉"): 800, ("西安", "南京"): 1000,
    ("西安", "潮州"): 1800,
    ("长沙", "武汉"): 350, ("长沙", "南京"): 800, ("长沙", "潮州"): 900,
    ("武汉", "南京"): 550, ("武汉", "潮州"): 1100,
    ("南京", "潮州"): 1200,
}


def distance_km(a: str, b: str) -> float:
    """取两城里程；表里没有就用 1200km 兜底。"""
    if a == b:
        return 0.0
    key = (a, b) if (a, b) in _RAW_DISTANCE else (b, a)
    return float(_RAW_DISTANCE.get(key, 1200))


def eateries_of(city: str) -> list[Eatery]:
    """浅拷贝，避免下游修改污染「数据库」。"""
    return [e.model_copy() for e in EATERIES.get(city, DEFAULT_EATERIES)]
