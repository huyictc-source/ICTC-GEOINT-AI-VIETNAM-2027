"""Vietnam Geo Brain — Structured open-source geospatial knowledge base for Vietnam.

Covers all 63 provincial-level administrative units with:
- Canonical Vietnamese name & ASCII normalized aliases
- Geographic region (8 Vietnam geographic regions)
- Representative center coordinates (WGS84)
- License plate prefixes (Thông tư 24/2023/TT-BCA & 79/2024/TT-BCA)
- Landline telephone area codes (Bộ TT&TT 2017–2027)
- Postal code 2-digit prefixes
- Terrain & biome tags, elevation range, major highways (QL/CT)
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass

# Vietnam WGS84 bounding box (including mainland and major islands)
VIETNAM_BBOX = {
    "min_lat": 8.18,
    "max_lat": 23.39,
    "min_lon": 102.14,
    "max_lon": 109.47,
}


def strip_vietnamese_diacritics(text: str) -> str:
    text = text.replace("đ", "d").replace("Đ", "D")
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch)).lower().strip()


@dataclass(frozen=True)
class ProvinceProfile:
    code: str
    name: str
    region: str
    lat: float
    lon: float
    plates: tuple[str, ...]
    phone_codes: tuple[str, ...]
    postal_prefixes: tuple[str, ...]
    terrain: tuple[str, ...]
    biomes: tuple[str, ...]
    elevation_m: tuple[int, int]
    highways: tuple[str, ...]
    aliases: tuple[str, ...] = ()


VIETNAM_PROVINCES: tuple[ProvinceProfile, ...] = (
    # Đồng bằng sông Hồng
    ProvinceProfile("VN-HN", "Hà Nội", "Đồng bằng sông Hồng", 21.0285, 105.8542, ("29", "30", "31", "32", "33", "40"), ("024",), ("10", "11", "12", "13", "14", "15"), ("đồng bằng", "đô thị"), ("đô thị", "lúa nước"), (5, 1281), ("QL1A", "QL2", "QL3", "QL5", "QL6", "QL32", "CT01", "CT04", "CT05"), ("ha noi", "hanoi", "thang long", "hoan kiem", "ba dinh", "cau giay", "dong da")),
    ProvinceProfile("VN-HP", "Hải Phòng", "Đồng bằng sông Hồng", 20.8449, 106.6881, ("15", "16"), ("0225",), ("18",), ("đồng bằng", "ven biển"), ("ven biển", "cảng biển"), (0, 331), ("QL5", "QL10", "CT04"), ("hai phong", "cat ba", "do son", "le chan")),
    ProvinceProfile("VN-BN", "Bắc Ninh", "Đồng bằng sông Hồng", 21.1861, 106.0763, ("99",), ("0222",), ("22",), ("đồng bằng", "công nghiệp"), ("lúa nước", "đô thị"), (3, 180), ("QL1A", "QL18", "QL38"), ("bac ninh", "tu son")),
    ProvinceProfile("VN-HD", "Hải Dương", "Đồng bằng sông Hồng", 20.9373, 106.3146, ("34",), ("0220",), ("17",), ("đồng bằng",), ("lúa nước",), (2, 600), ("QL5", "QL18", "QL37", "CT04"), ("hai duong", "chi linh")),
    ProvinceProfile("VN-HY", "Hưng Yên", "Đồng bằng sông Hồng", 20.6464, 106.0511, ("89",), ("0221",), ("16",), ("đồng bằng",), ("lúa nước", "cây ăn quả"), (2, 20), ("QL5", "QL39", "CT04"), ("hung yen", "van giang")),
    ProvinceProfile("VN-VP", "Vĩnh Phúc", "Đồng bằng sông Hồng", 21.3089, 105.6049, ("88",), ("0211",), ("28",), ("trung du", "núi thấp"), ("rừng trung du", "lúa nước"), (10, 1592), ("QL2", "CT05"), ("vinh phuc", "vinh yen", "tam dao")),
    ProvinceProfile("VN-HNM", "Hà Nam", "Đồng bằng sông Hồng", 20.5435, 105.9122, ("90",), ("0226",), ("40",), ("đồng bằng", "núi đá vôi"), ("lúa nước",), (2, 400), ("QL1A", "QL21", "CT01"), ("ha nam", "phu ly")),
    ProvinceProfile("VN-ND", "Nam Định", "Đồng bằng sông Hồng", 20.4388, 106.1621, ("18",), ("0228",), ("42",), ("đồng bằng", "ven biển"), ("lúa nước", "ven biển"), (0, 20), ("QL10", "QL21"), ("nam dinh",)),
    ProvinceProfile("VN-NB", "Ninh Bình", "Đồng bằng sông Hồng", 20.2506, 105.9745, ("35",), ("0229",), ("43",), ("đồng bằng", "karst đá vôi"), ("núi đá vôi", "lúa nước"), (2, 648), ("QL1A", "QL10", "CT01"), ("ninh binh", "trang an", "tam coc", "bai dinh")),
    ProvinceProfile("VN-TB", "Thái Bình", "Đồng bằng sông Hồng", 20.4463, 106.3366, ("17",), ("0227",), ("41",), ("đồng bằng", "ven biển"), ("lúa nước",), (0, 15), ("QL10", "QL39"), ("thai binh",)),
    # Đông Bắc Bộ
    ProvinceProfile("VN-QN", "Quảng Ninh", "Đông Bắc Bộ", 20.9599, 107.0425, ("14",), ("0203",), ("20",), ("ven biển", "đồi núi", "vịnh đảo"), ("ven biển", "rừng ngập mặn", "rừng thông"), (0, 1068), ("QL18", "CT06"), ("quang ninh", "ha long", "cam pha", "mong cai", "uong bi")),
    ProvinceProfile("VN-BG", "Bắc Giang", "Đông Bắc Bộ", 21.2731, 106.1946, ("98",), ("0204",), ("23",), ("trung du", "đồi núi"), ("cây ăn quả", "rừng keo"), (10, 1068), ("QL1A", "QL31", "QL37"), ("bac giang",)),
    ProvinceProfile("VN-TN", "Thái Nguyên", "Đông Bắc Bộ", 21.5942, 105.8482, ("20",), ("0208",), ("25",), ("trung du", "đồi núi"), ("đồi chè", "rừng keo"), (20, 1592), ("QL3", "CT07"), ("thai nguyen", "song cong", "pho yen")),
    ProvinceProfile("VN-PT", "Phú Thọ", "Đông Bắc Bộ", 21.3227, 105.4020, ("19",), ("0210",), ("29",), ("trung du", "đồi núi"), ("đồi cọ", "đồi chè"), (15, 1387), ("QL2", "QL32", "CT05"), ("phu tho", "viet tri", "den hung")),
    ProvinceProfile("VN-LS", "Lạng Sơn", "Đông Bắc Bộ", 21.8537, 106.7615, ("12",), ("0205",), ("24",), ("núi cao", "đồi núi"), ("rừng hồi", "rừng thông"), (150, 1541), ("QL1A", "QL4A", "QL4B", "CT01"), ("lang son", "dong dang", "huu nghi")),
    ProvinceProfile("VN-CB", "Cao Bằng", "Đông Bắc Bộ", 22.6663, 106.2522, ("11",), ("0206",), ("27",), ("núi cao", "karst đá vôi"), ("rừng núi cao",), (200, 1931), ("QL3", "QL4A", "QL34"), ("cao bang", "ban gioc")),
    ProvinceProfile("VN-BK", "Bắc Kạn", "Đông Bắc Bộ", 22.1470, 105.8348, ("97",), ("0209",), ("26",), ("núi cao", "đồi núi"), ("rừng núi cao",), (150, 1640), ("QL3", "QL279"), ("bac kan", "ba be")),
    ProvinceProfile("VN-TQ", "Tuyên Quang", "Đông Bắc Bộ", 21.8236, 105.2142, ("22",), ("0207",), ("30",), ("đồi núi", "trung du"), ("rừng keo", "rừng núi"), (50, 1574), ("QL2", "QL37", "CT02"), ("tuyen quang",)),
    ProvinceProfile("VN-HG", "Hà Giang", "Đông Bắc Bộ", 22.8233, 104.9836, ("23",), ("0219",), ("31",), ("núi cao", "karst đá vôi"), ("cao nguyên đá", "rừng núi cao"), (100, 2428), ("QL2", "QL4C", "QL34"), ("ha giang", "dong van", "meo vac", "lung cu")),
    # Tây Bắc Bộ
    ProvinceProfile("VN-LC", "Lào Cai", "Tây Bắc Bộ", 22.4856, 103.9707, ("24",), ("0214",), ("33",), ("núi cao",), ("ruộng bậc thang", "rừng núi cao"), (100, 3143), ("QL4D", "QL70", "CT05"), ("lao cai", "sa pa", "sapa", "fansipan", "bac ha")),
    ProvinceProfile("VN-YB", "Yên Bái", "Tây Bắc Bộ", 21.7168, 104.8986, ("21",), ("0216",), ("32",), ("núi cao", "đồi núi"), ("ruộng bậc thang", "rừng quế"), (50, 2985), ("QL32", "QL37", "QL70", "CT05"), ("yen bai", "mu cang chai")),
    ProvinceProfile("VN-HB", "Hòa Bình", "Tây Bắc Bộ", 20.8133, 105.3383, ("28",), ("0218",), ("35",), ("đồi núi", "thung lũng"), ("rừng núi", "lúa nước"), (30, 1500), ("QL6", "QL12B", "QL15"), ("hoa binh", "mai chau")),
    ProvinceProfile("VN-SL", "Sơn La", "Tây Bắc Bộ", 21.3256, 103.9188, ("26",), ("0212",), ("36",), ("núi cao", "cao nguyên"), ("đồi chè", "rừng núi cao"), (200, 2913), ("QL6", "QL37", "QL43"), ("son la", "moc chau")),
    ProvinceProfile("VN-DB", "Điện Biên", "Tây Bắc Bộ", 21.3860, 103.0230, ("27",), ("0215",), ("38",), ("núi cao", "thung lũng"), ("rừng núi cao", "lúa nước"), (400, 2100), ("QL6", "QL12", "QL279"), ("dien bien", "dien bien phu")),
    ProvinceProfile("VN-LCH", "Lai Châu", "Tây Bắc Bộ", 22.3862, 103.4703, ("25",), ("0213",), ("39",), ("núi cao",), ("rừng núi cao", "ruộng bậc thang"), (200, 3096), ("QL4D", "QL12", "QL32"), ("lai chau",)),
    # Bắc Trung Bộ
    ProvinceProfile("VN-TH", "Thanh Hóa", "Bắc Trung Bộ", 19.8067, 105.7852, ("36",), ("0237",), ("44",), ("đồng bằng", "ven biển", "đồi núi"), ("lúa nước", "ven biển", "rừng núi"), (0, 1560), ("QL1A", "QL15", "QL45", "QL47", "CT01"), ("thanh hoa", "sam son")),
    ProvinceProfile("VN-NA", "Nghệ An", "Bắc Trung Bộ", 18.6796, 105.6813, ("37",), ("0238",), ("46",), ("đồng bằng", "ven biển", "núi cao"), ("ven biển", "rừng núi", "lúa nước"), (0, 2711), ("QL1A", "QL7", "QL46", "QL48", "CT01"), ("nghe an", "tp vinh", "cua lo")),
    ProvinceProfile("VN-HT", "Hà Tĩnh", "Bắc Trung Bộ", 18.3428, 105.9057, ("38",), ("0239",), ("48",), ("ven biển", "đồi núi"), ("ven biển", "rừng keo"), (0, 2286), ("QL1A", "QL8", "CT01"), ("ha tinh",)),
    ProvinceProfile("VN-QB", "Quảng Bình", "Bắc Trung Bộ", 17.4689, 106.6223, ("73",), ("0232",), ("51",), ("ven biển", "karst đá vôi", "núi"), ("rừng núi đá vôi", "cát ven biển"), (0, 2017), ("QL1A", "QL12A", "CT01"), ("quang binh", "dong hoi", "phong nha")),
    ProvinceProfile("VN-QTR", "Quảng Trị", "Bắc Trung Bộ", 16.8163, 107.1003, ("74",), ("0233",), ("52",), ("ven biển", "đồi núi"), ("cát ven biển", "rừng keo"), (0, 1708), ("QL1A", "QL9", "CT01"), ("quang tri", "dong ha", "khe sanh")),
    ProvinceProfile("VN-HUE", "Huế", "Bắc Trung Bộ", 16.4637, 107.5909, ("75",), ("0234",), ("53",), ("đồng bằng", "ven biển", "đồi núi"), ("đô thị di sản", "rừng thông", "ven biển"), (0, 1774), ("QL1A", "QL49", "CT01"), ("thua thien hue", "tp hue", "kinh thanh hue", "lang co")),
    # Duyên hải Nam Trung Bộ
    ProvinceProfile("VN-DN", "Đà Nẵng", "Duyên hải Nam Trung Bộ", 16.0544, 108.2022, ("43",), ("0236",), ("55",), ("ven biển", "đô thị", "bán đảo núi"), ("ven biển", "đô thị", "rừng ven biển"), (0, 1487), ("QL1A", "QL14B", "CT01"), ("da nang", "danang", "hai chau", "son tra", "ngu hanh son", "ba na")),
    ProvinceProfile("VN-QNM", "Quảng Nam", "Duyên hải Nam Trung Bộ", 15.5736, 108.4740, ("92",), ("0235",), ("56",), ("ven biển", "đồi núi"), ("ven biển", "đô thị cổ", "rừng núi"), (0, 2598), ("QL1A", "QL14B", "QL14E", "CT01"), ("quang nam", "tam ky", "hoi an", "my son")),
    ProvinceProfile("VN-QNG", "Quảng Ngãi", "Duyên hải Nam Trung Bộ", 15.1214, 108.8044, ("76",), ("0255",), ("57",), ("ven biển", "đồi núi"), ("ven biển", "rừng keo"), (0, 1630), ("QL1A", "QL24", "CT01"), ("quang ngai", "ly son")),
    ProvinceProfile("VN-BDI", "Bình Định", "Duyên hải Nam Trung Bộ", 13.7829, 109.2197, ("77",), ("0256",), ("59",), ("ven biển", "đồi núi"), ("ven biển", "rừng dừa"), (0, 1200), ("QL1A", "QL19", "CT01"), ("binh dinh", "quy nhon")),
    ProvinceProfile("VN-PY", "Phú Yên", "Duyên hải Nam Trung Bộ", 13.0955, 109.3209, ("78",), ("0257",), ("62",), ("ven biển", "đồi núi"), ("ven biển", "lúa nước"), (0, 1592), ("QL1A", "QL25", "QL29", "CT01"), ("phu yen", "tuy hoa")),
    ProvinceProfile("VN-KH", "Khánh Hòa", "Duyên hải Nam Trung Bộ", 12.2388, 109.1967, ("79",), ("0258",), ("65",), ("ven biển", "vịnh đảo", "núi"), ("ven biển", "đô thị biển"), (0, 2051), ("QL1A", "QL26", "QL27C", "CT01"), ("khanh hoa", "nha trang", "cam ranh")),
    ProvinceProfile("VN-NT", "Ninh Thuận", "Duyên hải Nam Trung Bộ", 11.5643, 108.9886, ("85",), ("0259",), ("66",), ("ven biển", "bán khô hạn", "đồi núi"), ("cây bụi khô hạn", "vườn nho", "điện gió"), (0, 1652), ("QL1A", "QL27", "CT01"), ("ninh thuan", "phan rang")),
    ProvinceProfile("VN-BTH", "Bình Thuận", "Duyên hải Nam Trung Bộ", 10.9289, 108.1021, ("86",), ("0252",), ("80",), ("ven biển", "đồi cát"), ("cát ven biển", "thanh long", "điện gió"), (0, 1548), ("QL1A", "QL28", "QL55", "CT01"), ("binh thuan", "phan thiet", "mui ne")),
    # Tây Nguyên
    ProvinceProfile("VN-KT", "Kon Tum", "Tây Nguyên", 14.3497, 108.0005, ("82",), ("0260",), ("58",), ("cao nguyên", "núi cao"), ("đất đỏ bazan", "cà phê", "rừng thông"), (500, 2598), ("QL14", "QL24", "QL40"), ("kon tum", "mang den")),
    ProvinceProfile("VN-GL", "Gia Lai", "Tây Nguyên", 13.9833, 108.0000, ("81",), ("0269",), ("60",), ("cao nguyên", "đồi núi"), ("đất đỏ bazan", "cà phê", "cao su"), (400, 1748), ("QL14", "QL19", "QL25"), ("gia lai", "pleiku")),
    ProvinceProfile("VN-DL", "Đắk Lắk", "Tây Nguyên", 12.6667, 108.0500, ("47",), ("0262",), ("63",), ("cao nguyên",), ("đất đỏ bazan", "cà phê", "hồ tiêu"), (400, 2442), ("QL14", "QL26", "QL27"), ("dak lak", "buon ma thuot", "bmt")),
    ProvinceProfile("VN-DNO", "Đắk Nông", "Tây Nguyên", 12.0042, 107.6907, ("48",), ("0261",), ("64",), ("cao nguyên",), ("đất đỏ bazan", "cà phê", "hồ tiêu"), (500, 1982), ("QL14", "QL28"), ("dak nong", "gia nghia")),
    ProvinceProfile("VN-LD", "Lâm Đồng", "Tây Nguyên", 11.9404, 108.4583, ("49",), ("0263",), ("67",), ("cao nguyên", "núi cao"), ("rừng thông", "nhà kính nông nghiệp", "đồi chè", "đất đỏ bazan"), (300, 2287), ("QL20", "QL27", "QL28"), ("lam dong", "da lat", "dalat", "bao loc")),
    # Đông Nam Bộ
    ProvinceProfile("VN-SG", "TP. Hồ Chí Minh", "Đông Nam Bộ", 10.7769, 106.7009, ("41", "50", "51", "52", "53", "54", "55", "56", "57", "58", "59"), ("028",), ("70", "71", "72", "73", "74", "75", "76"), ("đồng bằng", "đô thị", "ven sông"), ("đô thị", "rừng ngập mặn"), (0, 32), ("QL1A", "QL13", "QL22", "CT01", "CT02"), ("ho chi minh", "tphcm", "tp hcm", "sai gon", "saigon", "thu duc", "binh thanh", "quan 1", "quan 7")),
    ProvinceProfile("VN-BD", "Bình Dương", "Đông Nam Bộ", 11.1667, 106.6667, ("61",), ("0274",), ("82",), ("đồng bằng", "công nghiệp"), ("cao su", "đô thị công nghiệp"), (10, 82), ("QL13", "QL1K"), ("binh duong", "thu dau mot", "di an", "thuan an")),
    ProvinceProfile("VN-DNA", "Đồng Nai", "Đông Nam Bộ", 10.9453, 106.8243, ("39", "60"), ("0251",), ("81",), ("đồng bằng", "đồi thấp"), ("cao su", "công nghiệp", "đất đỏ bazan"), (5, 837), ("QL1A", "QL20", "QL51", "CT01"), ("dong nai", "bien hoa", "long thanh")),
    ProvinceProfile("VN-BRVT", "Bà Rịa - Vũng Tàu", "Đông Nam Bộ", 10.3460, 107.0843, ("72",), ("0254",), ("79",), ("ven biển", "bán đảo"), ("ven biển", "cảng biển"), (0, 491), ("QL51", "QL55", "QL56"), ("ba ria", "vung tau", "con dao", "phu my")),
    ProvinceProfile("VN-BP", "Bình Phước", "Đông Nam Bộ", 11.7512, 106.7235, ("93",), ("0271",), ("83",), ("đồi thấp", "cao nguyên chuyển tiếp"), ("cao su", "điều", "đất đỏ bazan"), (50, 736), ("QL13", "QL14"), ("binh phuoc", "dong xoai")),
    ProvinceProfile("VN-TNI", "Tây Ninh", "Đông Nam Bộ", 11.3100, 106.0983, ("70",), ("0276",), ("84",), ("đồng bằng", "núi đơn độc"), ("cao su", "mía", "lúa nước"), (5, 986), ("QL22", "QL22B"), ("tay ninh", "nui ba den", "moc bai")),
    # Đồng bằng sông Cửu Long
    ProvinceProfile("VN-CT", "Cần Thơ", "Đồng bằng sông Cửu Long", 10.0452, 105.7469, ("65",), ("0292",), ("90",), ("đồng bằng sông nước", "đô thị"), ("sông nước", "vườn cây ăn trái", "lúa nước"), (0, 5), ("QL1A", "QL91", "CT01"), ("can tho", "ninh kieu", "cai rang")),
    ProvinceProfile("VN-LA", "Long An", "Đồng bằng sông Cửu Long", 10.5359, 106.4137, ("62",), ("0272",), ("85",), ("đồng bằng sông nước",), ("lúa nước", "rừng tràm"), (0, 5), ("QL1A", "QL50", "QL62", "CT01"), ("long an", "tan an")),
    ProvinceProfile("VN-TG", "Tiền Giang", "Đồng bằng sông Cửu Long", 10.3600, 106.3600, ("63",), ("0273",), ("86",), ("đồng bằng sông nước", "ven biển"), ("vườn cây ăn trái", "lúa nước"), (0, 4), ("QL1A", "QL50", "CT01"), ("tien giang", "my tho")),
    ProvinceProfile("VN-BT", "Bến Tre", "Đồng bằng sông Cửu Long", 10.2433, 106.3756, ("71",), ("0275",), ("93",), ("đồng bằng sông nước", "ven biển"), ("rừng dừa", "vườn cây ăn trái"), (0, 3), ("QL57", "QL60"), ("ben tre",)),
    ProvinceProfile("VN-TV", "Trà Vinh", "Đồng bằng sông Cửu Long", 9.9347, 106.3453, ("84",), ("0294",), ("94",), ("đồng bằng sông nước", "ven biển"), ("lúa nước", "rừng dừa", "chùa khmer"), (0, 4), ("QL53", "QL54", "QL60"), ("tra vinh",)),
    ProvinceProfile("VN-VL", "Vĩnh Long", "Đồng bằng sông Cửu Long", 10.2537, 105.9722, ("64",), ("0270",), ("89",), ("đồng bằng sông nước",), ("vườn cây ăn trái", "lúa nước"), (0, 4), ("QL1A", "QL53", "QL57", "CT01"), ("vinh long",)),
    ProvinceProfile("VN-DT", "Đồng Tháp", "Đồng bằng sông Cửu Long", 10.4560, 105.6319, ("66",), ("0277",), ("87",), ("đồng bằng sông nước",), ("sen", "rừng tràm", "lúa nước"), (0, 5), ("QL30", "QL80"), ("dong thap", "cao lanh", "sa dec")),
    ProvinceProfile("VN-AG", "An Giang", "Đồng bằng sông Cửu Long", 10.3864, 105.4352, ("67",), ("0296",), ("88",), ("đồng bằng sông nước", "núi thấp"), ("thốt nốt", "lúa nước", "chùa khmer"), (0, 710), ("QL91", "QL91C"), ("an giang", "long xuyen", "chau doc")),
    ProvinceProfile("VN-KG", "Kiên Giang", "Đồng bằng sông Cửu Long", 10.0125, 105.0809, ("68",), ("0297",), ("92",), ("ven biển", "đồng bằng", "đảo"), ("ven biển", "lúa nước", "đảo nhiệt đới"), (0, 603), ("QL61", "QL63", "QL80"), ("kien giang", "rach gia", "phu quoc", "ha tien")),
    ProvinceProfile("VN-HG2", "Hậu Giang", "Đồng bằng sông Cửu Long", 9.7579, 105.6413, ("95",), ("0293",), ("91",), ("đồng bằng sông nước",), ("lúa nước", "sông nước"), (0, 3), ("QL1A", "QL61", "QL61B"), ("hau giang", "vi thanh")),
    ProvinceProfile("VN-ST", "Sóc Trăng", "Đồng bằng sông Cửu Long", 9.6025, 105.9739, ("83",), ("0299",), ("95",), ("đồng bằng sông nước", "ven biển"), ("lúa nước", "chùa khmer", "rừng ngập mặn"), (0, 3), ("QL1A", "QL60"), ("soc trang",)),
    ProvinceProfile("VN-BL", "Bạc Liêu", "Đồng bằng sông Cửu Long", 9.2940, 105.7216, ("94",), ("0291",), ("96",), ("đồng bằng sông nước", "ven biển"), ("điện gió ven biển", "nuôi tôm", "lúa nước"), (0, 3), ("QL1A",), ("bac lieu",)),
    ProvinceProfile("VN-CM", "Cà Mau", "Đồng bằng sông Cửu Long", 9.1768, 105.1524, ("69",), ("0290",), ("97",), ("đồng bằng sông nước", "ven biển"), ("rừng ngập mặn", "rừng tràm", "nuôi tôm"), (0, 3), ("QL1A", "QL63"), ("ca mau", "dat mui")),
)

PROVINCE_BY_CODE: dict[str, ProvinceProfile] = {p.code: p for p in VIETNAM_PROVINCES}
PLATE_TO_PROVINCE: dict[str, ProvinceProfile] = {
    plate: p for p in VIETNAM_PROVINCES for plate in p.plates
}
PHONE_TO_PROVINCE: dict[str, ProvinceProfile] = {
    phone: p for p in VIETNAM_PROVINCES for phone in p.phone_codes
}


def is_in_vietnam(lat: float, lon: float) -> bool:
    return (
        VIETNAM_BBOX["min_lat"] <= lat <= VIETNAM_BBOX["max_lat"]
        and VIETNAM_BBOX["min_lon"] <= lon <= VIETNAM_BBOX["max_lon"]
    )


def nearest_province(lat: float, lon: float) -> tuple[ProvinceProfile, float]:
    """Return nearest province profile and approximate distance in km (Haversine)."""
    import math

    best_p = VIETNAM_PROVINCES[0]
    best_dist = float("inf")
    for p in VIETNAM_PROVINCES:
        dlat = math.radians(p.lat - lat)
        dlon = math.radians(p.lon - lon)
        a = (
            math.sin(dlat / 2) ** 2
            + math.cos(math.radians(lat))
            * math.cos(math.radians(p.lat))
            * math.sin(dlon / 2) ** 2
        )
        c = 2 * math.asin(min(1.0, math.sqrt(a)))
        dist_km = 6371.0 * c
        if dist_km < best_dist:
            best_dist = dist_km
            best_p = p
    return best_p, round(best_dist, 2)


def search_provinces_in_text(text: str) -> list[tuple[ProvinceProfile, str]]:
    """Find mentions of Vietnamese provinces/cities/iconic landmarks in text."""
    norm = f" {strip_vietnamese_diacritics(text)} "
    matches: list[tuple[ProvinceProfile, str]] = []
    seen: set[str] = set()

    # 1. Iconic Vietnam landmarks -> precise province mapping
    for landmark, prov_code in ICONIC_LANDMARKS.items():
        if f" {landmark} " in norm or f",{landmark}" in norm or f"{landmark}," in norm:
            prov = PROVINCE_BY_CODE.get(prov_code)
            if prov and prov.code not in seen:
                seen.add(prov.code)
                matches.append((prov, landmark))

    # 2. Province names & district/city aliases
    for p in VIETNAM_PROVINCES:
        terms = [strip_vietnamese_diacritics(p.name), *p.aliases]
        for term in terms:
            if len(term) < 4:
                continue
            if f" {term} " in norm or f",{term}" in norm or f"{term}," in norm:
                if p.code not in seen:
                    seen.add(p.code)
                    matches.append((p, term))
                break
    return matches


ICONIC_LANDMARKS: dict[str, str] = {
    "ho guom": "VN-HN",
    "ho hoan kiem": "VN-HN",
    "van mieu": "VN-HN",
    "lang bac": "VN-HN",
    "cau long bien": "VN-HN",
    "cau nhat tan": "VN-HN",
    "cho ben thanh": "VN-SG",
    "landmark 81": "VN-SG",
    "bitexco": "VN-SG",
    "dinh doc lap": "VN-SG",
    "pho di bo nguyen hue": "VN-SG",
    "nha tho duc ba": "VN-SG",
    "cau rong": "VN-DN",
    "cau vang": "VN-DN",
    "cau song han": "VN-DN",
    "bien my khe": "VN-DN",
    "ban dao son tra": "VN-DN",
    "pho co hoi an": "VN-QNM",
    "chua cau": "VN-QNM",
    "chua thien mu": "VN-HUE",
    "dai noi hue": "VN-HUE",
    "cau truong tien": "VN-HUE",
    "vinh ha long": "VN-QN",
    "cau bai chay": "VN-QN",
    "dinh fansipan": "VN-LC",
    "nha tho da sa pa": "VN-LC",
    "cot co lung cu": "VN-HG",
    "deo ma pi leng": "VN-HG",
    "thac ban gioc": "VN-CB",
    "ho xuan huong": "VN-LD",
    "quang truong lam vien": "VN-LD",
    "doi che cau dat": "VN-LD",
    "thap ba ponagar": "VN-KH",
    "cho noi cai rang": "VN-CT",
    "ben ninh kieu": "VN-CT",
    "mui ca mau": "VN-CM",
    "dao phu quoc": "VN-KG",
    "tuong chua kito": "VN-BRVT",
    "nui ba den": "VN-TNI",
}

