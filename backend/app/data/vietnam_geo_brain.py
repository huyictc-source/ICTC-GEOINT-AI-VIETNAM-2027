"""Vietnam Geo Brain — Structured open-source geospatial knowledge base for Vietnam (2025–2027).

Updated to the 34 provincial-level administrative units under National Assembly Resolution
202/2025/QH15 (effective July 1, 2025; 28 provinces + 6 centrally governed cities), while
preserving 100% backward compatibility with all 63 former province names, license plate
prefixes (11–99), landline area codes (02x), postal prefixes, and multi-anchor spatial lookup.
"""

from __future__ import annotations

import math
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
    merged_from: tuple[str, ...] = ()


# 34 Provincial-level Administrative Units of Vietnam (Nghị quyết 202/2025/QH15)
VIETNAM_PROVINCES: tuple[ProvinceProfile, ...] = (
    # --- ĐỒNG BẰNG SÔNG HỒNG ---
    ProvinceProfile(
        "VN-HN", "Hà Nội", "Đồng bằng sông Hồng", 21.0285, 105.8542,
        ("29", "30", "31", "32", "33", "40"), ("024",), ("10", "11", "12", "13", "14", "15"),
        ("đồng bằng", "đô thị"), ("đô thị", "lúa nước"), (5, 1281),
        ("QL1A", "QL2", "QL3", "QL5", "QL6", "QL32", "CT01", "CT04", "CT05"),
        ("ha noi", "hanoi", "thang long", "hoan kiem", "ba dinh", "cau giay", "dong da", "son tay"),
        ("Hà Nội",),
    ),
    ProvinceProfile(
        "VN-HP", "Hải Phòng", "Đồng bằng sông Hồng", 20.8449, 106.6881,
        ("15", "16", "34"), ("0225", "0220"), ("18", "17"),
        ("đồng bằng", "ven biển"), ("ven biển", "cảng biển", "lúa nước"), (0, 600),
        ("QL5", "QL10", "QL18", "QL37", "CT04"),
        ("hai phong", "cat ba", "do son", "le chan", "hai duong", "chi linh"),
        ("Hải Phòng", "Hải Dương"),
    ),
    ProvinceProfile(
        "VN-BN", "Bắc Ninh", "Đồng bằng sông Hồng", 21.1861, 106.0763,
        ("99", "98"), ("0222", "0204"), ("22", "23"),
        ("đồng bằng", "trung du", "công nghiệp"), ("lúa nước", "đô thị", "cây ăn quả"), (3, 1068),
        ("QL1A", "QL18", "QL31", "QL37", "QL38"),
        ("bac ninh", "tu son", "bac giang", "luc ngan"),
        ("Bắc Ninh", "Bắc Giang"),
    ),
    ProvinceProfile(
        "VN-HY", "Hưng Yên", "Đồng bằng sông Hồng", 20.6464, 106.0511,
        ("89", "17"), ("0221", "0227"), ("16", "41"),
        ("đồng bằng", "ven biển"), ("lúa nước", "cây ăn quả"), (0, 20),
        ("QL5", "QL10", "QL39", "CT04"),
        ("hung yen", "van giang", "thai binh"),
        ("Hưng Yên", "Thái Bình"),
    ),
    ProvinceProfile(
        "VN-NB", "Ninh Bình", "Đồng bằng sông Hồng", 20.2506, 105.9745,
        ("35", "90", "18"), ("0229", "0226", "0228"), ("43", "40", "42"),
        ("đồng bằng", "karst đá vôi", "ven biển"), ("núi đá vôi", "lúa nước", "ven biển"), (0, 648),
        ("QL1A", "QL10", "QL21", "CT01"),
        ("ninh binh", "trang an", "tam coc", "bai dinh", "ha nam", "phu ly", "nam dinh"),
        ("Ninh Bình", "Hà Nam", "Nam Định"),
    ),

    # --- TRUNG DU VÀ MIỀN NÚI PHÍA BẮC ---
    ProvinceProfile(
        "VN-QN", "Quảng Ninh", "Đông Bắc Bộ", 20.9599, 107.0425,
        ("14",), ("0203",), ("20",),
        ("ven biển", "đồi núi", "vịnh đảo"), ("ven biển", "rừng ngập mặn", "rừng thông"), (0, 1068),
        ("QL18", "CT06"),
        ("quang ninh", "ha long", "cam pha", "mong cai", "uong bi"),
        ("Quảng Ninh",),
    ),
    ProvinceProfile(
        "VN-TQ", "Tuyên Quang", "Đông Bắc Bộ", 21.8236, 105.2142,
        ("22", "23"), ("0207", "0219"), ("30", "31"),
        ("núi cao", "karst đá vôi", "đồi núi"), ("cao nguyên đá", "rừng núi cao"), (50, 2428),
        ("QL2", "QL4C", "QL34", "QL37", "CT02"),
        ("tuyen quang", "ha giang", "dong van", "meo vac", "lung cu"),
        ("Tuyên Quang", "Hà Giang"),
    ),
    ProvinceProfile(
        "VN-CB", "Cao Bằng", "Đông Bắc Bộ", 22.6663, 106.2522,
        ("11",), ("0206",), ("27",),
        ("núi cao", "karst đá vôi"), ("rừng núi cao",), (200, 1931),
        ("QL3", "QL4A", "QL34"),
        ("cao bang", "ban gioc"),
        ("Cao Bằng",),
    ),
    ProvinceProfile(
        "VN-TN", "Thái Nguyên", "Đông Bắc Bộ", 21.5942, 105.8482,
        ("20", "97"), ("0208", "0209"), ("25", "26"),
        ("trung du", "đồi núi", "núi cao"), ("đồi chè", "rừng keo", "rừng núi cao"), (20, 1640),
        ("QL3", "QL279", "CT07"),
        ("thai nguyen", "song cong", "pho yen", "bac kan", "ba be"),
        ("Thái Nguyên", "Bắc Kạn"),
    ),
    ProvinceProfile(
        "VN-LS", "Lạng Sơn", "Đông Bắc Bộ", 21.8537, 106.7615,
        ("12",), ("0205",), ("24",),
        ("núi cao", "đồi núi"), ("rừng hồi", "rừng thông"), (150, 1541),
        ("QL1A", "QL4A", "QL4B", "CT01"),
        ("lang son", "dong dang", "huu nghi"),
        ("Lạng Sơn",),
    ),
    ProvinceProfile(
        "VN-PT", "Phú Thọ", "Đông Bắc Bộ", 21.3227, 105.4020,
        ("19", "88", "28"), ("0210", "0211", "0218"), ("29", "28", "35"),
        ("trung du", "đồi núi", "thung lũng"), ("đồi cọ", "đồi chè", "rừng núi"), (10, 1592),
        ("QL2", "QL6", "QL12B", "QL15", "QL32", "CT05"),
        ("phu tho", "viet tri", "den hung", "vinh phuc", "vinh yen", "tam dao", "hoa binh", "mai chau"),
        ("Phú Thọ", "Vĩnh Phúc", "Hòa Bình"),
    ),
    ProvinceProfile(
        "VN-LC", "Lào Cai", "Tây Bắc Bộ", 22.4856, 103.9707,
        ("24", "21"), ("0214", "0216"), ("33", "32"),
        ("núi cao", "đồi núi"), ("ruộng bậc thang", "rừng núi cao", "rừng quế"), (50, 3143),
        ("QL4D", "QL32", "QL37", "QL70", "CT05"),
        ("lao cai", "sa pa", "sapa", "fansipan", "bac ha", "yen bai", "mu cang chai"),
        ("Lào Cai", "Yên Bái"),
    ),
    ProvinceProfile(
        "VN-SL", "Sơn La", "Tây Bắc Bộ", 21.3256, 103.9188,
        ("26",), ("0212",), ("36",),
        ("núi cao", "cao nguyên"), ("đồi chè", "rừng núi cao"), (200, 2913),
        ("QL6", "QL37", "QL43"),
        ("son la", "moc chau"),
        ("Sơn La",),
    ),
    ProvinceProfile(
        "VN-DB", "Điện Biên", "Tây Bắc Bộ", 21.3860, 103.0230,
        ("27",), ("0215",), ("38",),
        ("núi cao", "thung lũng"), ("rừng núi cao", "lúa nước"), (400, 2100),
        ("QL6", "QL12", "QL279"),
        ("dien bien", "dien bien phu"),
        ("Điện Biên",),
    ),
    ProvinceProfile(
        "VN-LCH", "Lai Châu", "Tây Bắc Bộ", 22.3862, 103.4703,
        ("25",), ("0213",), ("39",),
        ("núi cao",), ("rừng núi cao", "ruộng bậc thang"), (200, 3096),
        ("QL4D", "QL12", "QL32"),
        ("lai chau",),
        ("Lai Châu",),
    ),

    # --- BẮC TRUNG BỘ ---
    ProvinceProfile(
        "VN-TH", "Thanh Hóa", "Bắc Trung Bộ", 19.8067, 105.7852,
        ("36",), ("0237",), ("44",),
        ("đồng bằng", "ven biển", "đồi núi"), ("lúa nước", "ven biển", "rừng núi"), (0, 1560),
        ("QL1A", "QL15", "QL45", "QL47", "CT01"),
        ("thanh hoa", "sam son"),
        ("Thanh Hóa",),
    ),
    ProvinceProfile(
        "VN-NA", "Nghệ An", "Bắc Trung Bộ", 18.6796, 105.6813,
        ("37",), ("0238",), ("46",),
        ("đồng bằng", "ven biển", "núi cao"), ("ven biển", "rừng núi", "lúa nước"), (0, 2711),
        ("QL1A", "QL7", "QL46", "QL48", "CT01"),
        ("nghe an", "tp vinh", "cua lo"),
        ("Nghệ An",),
    ),
    ProvinceProfile(
        "VN-HT", "Hà Tĩnh", "Bắc Trung Bộ", 18.3428, 105.9057,
        ("38",), ("0239",), ("48",),
        ("ven biển", "đồi núi"), ("ven biển", "rừng keo"), (0, 2286),
        ("QL1A", "QL8", "CT01"),
        ("ha tinh",),
        ("Hà Tĩnh",),
    ),
    ProvinceProfile(
        "VN-QTR", "Quảng Trị", "Bắc Trung Bộ", 16.8163, 107.1003,
        ("74", "73"), ("0233", "0232"), ("52", "51"),
        ("ven biển", "karst đá vôi", "đồi núi"), ("rừng núi đá vôi", "cát ven biển", "rừng keo"), (0, 2017),
        ("QL1A", "QL9", "QL12A", "CT01"),
        ("quang tri", "dong ha", "khe sanh", "quang binh", "dong hoi", "phong nha"),
        ("Quảng Trị", "Quảng Bình"),
    ),
    ProvinceProfile(
        "VN-HUE", "Huế", "Bắc Trung Bộ", 16.4637, 107.5909,
        ("75",), ("0234",), ("53",),
        ("đồng bằng", "ven biển", "đồi núi"), ("đô thị di sản", "rừng thông", "ven biển"), (0, 1774),
        ("QL1A", "QL49", "CT01"),
        ("thua thien hue", "tp hue", "kinh thanh hue", "lang co"),
        ("Huế",),
    ),

    # --- DUYÊN HẢI NAM TRUNG BỘ & TÂY NGUYÊN ---
    ProvinceProfile(
        "VN-DN", "Đà Nẵng", "Duyên hải Nam Trung Bộ", 16.0544, 108.2022,
        ("43", "92"), ("0236", "0235"), ("55", "56"),
        ("ven biển", "đô thị", "đồi núi"), ("ven biển", "đô thị", "đô thị cổ"), (0, 2598),
        ("QL1A", "QL14B", "QL14E", "CT01"),
        ("da nang", "danang", "hai chau", "son tra", "ngu hanh son", "ba na", "quang nam", "tam ky", "hoi an", "my son"),
        ("Đà Nẵng", "Quảng Nam"),
    ),
    ProvinceProfile(
        "VN-QNG", "Quảng Ngãi", "Duyên hải Nam Trung Bộ", 15.1214, 108.8044,
        ("76", "82"), ("0255", "0260"), ("57", "58"),
        ("ven biển", "cao nguyên", "núi cao"), ("ven biển", "đất đỏ bazan", "cà phê", "rừng thông"), (0, 2598),
        ("QL1A", "QL14", "QL24", "QL40", "CT01"),
        ("quang ngai", "ly son", "kon tum", "mang den"),
        ("Quảng Ngãi", "Kon Tum"),
    ),
    ProvinceProfile(
        "VN-GL", "Gia Lai", "Tây Nguyên - Nam Trung Bộ", 13.9833, 108.0000,
        ("81", "77"), ("0269", "0256"), ("60", "59"),
        ("cao nguyên", "ven biển", "đồi núi"), ("đất đỏ bazan", "cà phê", "ven biển", "rừng dừa"), (0, 1748),
        ("QL1A", "QL14", "QL19", "QL25", "CT01"),
        ("gia lai", "pleiku", "binh dinh", "quy nhon"),
        ("Gia Lai", "Bình Định"),
    ),
    ProvinceProfile(
        "VN-DL", "Đắk Lắk", "Tây Nguyên - Nam Trung Bộ", 12.6667, 108.0500,
        ("47", "78"), ("0262", "0257"), ("63", "62"),
        ("cao nguyên", "ven biển", "đồi núi"), ("đất đỏ bazan", "cà phê", "hồ tiêu", "ven biển"), (0, 2442),
        ("QL1A", "QL14", "QL25", "QL26", "QL27", "QL29", "CT01"),
        ("dak lak", "buon ma thuot", "bmt", "phu yen", "tuy hoa"),
        ("Đắk Lắk", "Phú Yên"),
    ),
    ProvinceProfile(
        "VN-KH", "Khánh Hòa", "Duyên hải Nam Trung Bộ", 12.2388, 109.1967,
        ("79", "85"), ("0258", "0259"), ("65", "66"),
        ("ven biển", "vịnh đảo", "bán khô hạn"), ("ven biển", "đô thị biển", "vườn nho", "điện gió"), (0, 2051),
        ("QL1A", "QL26", "QL27", "QL27C", "CT01"),
        ("khanh hoa", "nha trang", "cam ranh", "ninh thuan", "phan rang"),
        ("Khánh Hòa", "Ninh Thuận"),
    ),
    ProvinceProfile(
        "VN-LD", "Lâm Đồng", "Tây Nguyên - Nam Trung Bộ", 11.9404, 108.4583,
        ("49", "48", "86"), ("0263", "0261", "0252"), ("67", "64", "80"),
        ("cao nguyên", "núi cao", "ven biển", "đồi cát"),
        ("rừng thông", "nhà kính nông nghiệp", "đồi chè", "đất đỏ bazan", "cà phê", "thanh long"),
        (0, 2287),
        ("QL1A", "QL14", "QL20", "QL27", "QL28", "QL55", "CT01"),
        ("lam dong", "da lat", "dalat", "bao loc", "dak nong", "gia nghia", "binh thuan", "phan thiet", "mui ne"),
        ("Lâm Đồng", "Đắk Nông", "Bình Thuận"),
    ),

    # --- ĐÔNG NAM BỘ ---
    ProvinceProfile(
        "VN-SG", "TP. Hồ Chí Minh", "Đông Nam Bộ", 10.7769, 106.7009,
        ("41", "50", "51", "52", "53", "54", "55", "56", "57", "58", "59", "61", "72"),
        ("028", "0274", "0254"),
        ("70", "71", "72", "73", "74", "75", "76", "82", "79"),
        ("đồng bằng", "đô thị", "công nghiệp", "ven biển"),
        ("đô thị", "đô thị công nghiệp", "rừng ngập mặn", "cảng biển"),
        (0, 491),
        ("QL1A", "QL1K", "QL13", "QL22", "QL51", "QL55", "QL56", "CT01", "CT02"),
        (
            "ho chi minh", "tphcm", "tp hcm", "sai gon", "saigon", "thu duc", "binh thanh",
            "quan 1", "quan 7", "binh duong", "thu dau mot", "di an", "thuan an", "ben cat",
            "tan uyen", "ba ria", "vung tau", "con dao", "phu my",
        ),
        ("TP. Hồ Chí Minh", "Bình Dương", "Bà Rịa - Vũng Tàu"),
    ),
    ProvinceProfile(
        "VN-DNA", "Đồng Nai", "Đông Nam Bộ", 10.9453, 106.8243,
        ("39", "60", "93"), ("0251", "0271"), ("81", "83"),
        ("đồng bằng", "đồi thấp", "cao nguyên chuyển tiếp"),
        ("cao su", "công nghiệp", "điều", "đất đỏ bazan"),
        (5, 837),
        ("QL1A", "QL13", "QL14", "QL20", "QL51", "CT01"),
        ("dong nai", "bien hoa", "long thanh", "long khanh", "binh phuoc", "dong xoai"),
        ("Đồng Nai", "Bình Phước"),
    ),
    ProvinceProfile(
        "VN-TNI", "Tây Ninh", "Đông Nam Bộ", 11.3100, 106.0983,
        ("70", "62"), ("0276", "0272"), ("84", "85"),
        ("đồng bằng", "đồng bằng sông nước", "núi đơn độc"),
        ("cao su", "mía", "lúa nước", "rừng tràm"),
        (0, 986),
        ("QL1A", "QL22", "QL22B", "QL50", "QL62", "CT01"),
        ("tay ninh", "nui ba den", "moc bai", "long an", "tan an"),
        ("Tây Ninh", "Long An"),
    ),

    # --- ĐỒNG BẰNG SÔNG CỬU LONG ---
    ProvinceProfile(
        "VN-CT", "Cần Thơ", "Đồng bằng sông Cửu Long", 10.0452, 105.7469,
        ("65", "83", "95"), ("0292", "0299", "0293"), ("90", "95", "91"),
        ("đồng bằng sông nước", "đô thị", "ven biển"),
        ("sông nước", "vườn cây ăn trái", "lúa nước", "chùa khmer"),
        (0, 5),
        ("QL1A", "QL60", "QL61", "QL61B", "QL91", "CT01"),
        ("can tho", "ninh kieu", "cai rang", "soc trang", "hau giang", "vi thanh"),
        ("Cần Thơ", "Sóc Trăng", "Hậu Giang"),
    ),
    ProvinceProfile(
        "VN-DT", "Đồng Tháp", "Đồng bằng sông Cửu Long", 10.4560, 105.6319,
        ("66", "63"), ("0277", "0273"), ("87", "86"),
        ("đồng bằng sông nước", "ven biển"),
        ("sen", "rừng tràm", "vườn cây ăn trái", "lúa nước"),
        (0, 5),
        ("QL1A", "QL30", "QL50", "QL80", "CT01"),
        ("dong thap", "cao lanh", "sa dec", "tien giang", "my tho"),
        ("Đồng Tháp", "Tiền Giang"),
    ),
    ProvinceProfile(
        "VN-VL", "Vĩnh Long", "Đồng bằng sông Cửu Long", 10.2537, 105.9722,
        ("64", "71", "84"), ("0270", "0275", "0294"), ("89", "93", "94"),
        ("đồng bằng sông nước", "ven biển"),
        ("vườn cây ăn trái", "rừng dừa", "lúa nước", "chùa khmer"),
        (0, 4),
        ("QL1A", "QL53", "QL54", "QL57", "QL60", "CT01"),
        ("vinh long", "ben tre", "tra vinh"),
        ("Vĩnh Long", "Bến Tre", "Trà Vinh"),
    ),
    ProvinceProfile(
        "VN-AG", "An Giang", "Đồng bằng sông Cửu Long", 10.3864, 105.4352,
        ("67", "68"), ("0296", "0297"), ("88", "92"),
        ("đồng bằng sông nước", "núi thấp", "ven biển", "đảo"),
        ("thốt nốt", "lúa nước", "chùa khmer", "đảo nhiệt đới"),
        (0, 710),
        ("QL61", "QL63", "QL80", "QL91", "QL91C"),
        ("an giang", "long xuyen", "chau doc", "kien giang", "rach gia", "phu quoc", "ha tien"),
        ("An Giang", "Kiên Giang"),
    ),
    ProvinceProfile(
        "VN-CM", "Cà Mau", "Đồng bằng sông Cửu Long", 9.1768, 105.1524,
        ("69", "94"), ("0290", "0291"), ("97", "96"),
        ("đồng bằng sông nước", "ven biển"),
        ("rừng ngập mặn", "rừng tràm", "điện gió ven biển", "nuôi tôm"),
        (0, 3),
        ("QL1A", "QL63"),
        ("ca mau", "dat mui", "bac lieu"),
        ("Cà Mau", "Bạc Liêu"),
    ),
)

PROVINCE_BY_CODE: dict[str, ProvinceProfile] = {p.code: p for p in VIETNAM_PROVINCES}
PLATE_TO_PROVINCE: dict[str, ProvinceProfile] = {
    plate: p for p in VIETNAM_PROVINCES for plate in p.plates
}
PHONE_TO_PROVINCE: dict[str, ProvinceProfile] = {
    phone: p for p in VIETNAM_PROVINCES for phone in p.phone_codes
}

# Multi-point sub-provincial anchors (all former provincial capitals + key border cities/districts)
# Format: (province_code, lat, lon, area_label_vi)
PROVINCE_EXTRA_ANCHORS: tuple[tuple[str, float, float, str], ...] = (
    # TP. Hồ Chí Minh (TP.HCM + Bình Dương + Bà Rịa - Vũng Tàu)
    ("VN-SG", 10.7769, 106.7009, "Trung tâm TP. Hồ Chí Minh"),
    ("VN-SG", 10.8494, 106.7537, "Thủ Đức"),
    ("VN-SG", 10.9733, 106.4933, "Củ Chi"),
    ("VN-SG", 10.4114, 106.9547, "Cần Giờ"),
    ("VN-SG", 10.7200, 106.5900, "Bình Chánh"),
    ("VN-SG", 10.9804, 106.6519, "Thủ Dầu Một (Bình Dương cũ)"),
    ("VN-SG", 10.9069, 106.7695, "Dĩ An (Bình Dương cũ)"),
    ("VN-SG", 10.9167, 106.7000, "Thuận An (Bình Dương cũ)"),
    ("VN-SG", 11.1500, 106.6000, "Bến Cát (Bình Dương cũ)"),
    ("VN-SG", 11.0667, 106.7833, "Tân Uyên (Bình Dương cũ)"),
    ("VN-SG", 11.2750, 106.6450, "Bàu Bàng (Bình Dương cũ)"),
    ("VN-SG", 10.3460, 107.0843, "Vũng Tàu (BR-VT cũ)"),
    ("VN-SG", 10.4960, 107.1680, "Bà Rịa (BR-VT cũ)"),
    ("VN-SG", 10.5850, 107.0650, "Phú Mỹ (BR-VT cũ)"),
    # Đồng Nai (Đồng Nai + Bình Phước)
    ("VN-DNA", 10.9453, 106.8243, "Biên Hòa"),
    ("VN-DNA", 10.7850, 106.9500, "Long Thành"),
    ("VN-DNA", 10.9280, 107.2430, "Long Khánh"),
    ("VN-DNA", 10.6750, 106.9100, "Nhơn Trạch"),
    ("VN-DNA", 11.5350, 106.8830, "Đồng Xoài (Bình Phước cũ)"),
    ("VN-DNA", 11.7512, 106.7235, "Bình Phước (cũ)"),
    # Tây Ninh (Tây Ninh + Long An)
    ("VN-TNI", 10.5359, 106.4137, "Tân An (Long An cũ)"),
    ("VN-TNI", 10.6400, 106.4800, "Bến Lức (Long An cũ)"),
    # ĐBSCL merged centers
    ("VN-DT", 10.3600, 106.3600, "Mỹ Tho (Tiền Giang cũ)"),
    ("VN-VL", 10.2433, 106.3756, "Bến Tre (cũ)"),
    ("VN-VL", 9.9347, 106.3453, "Trà Vinh (cũ)"),
    ("VN-AG", 10.0125, 105.0809, "Rạch Giá (Kiên Giang cũ)"),
    ("VN-AG", 10.2899, 103.9840, "Phú Quốc (Kiên Giang cũ)"),
    ("VN-CT", 9.6025, 105.9739, "Sóc Trăng (cũ)"),
    ("VN-CT", 9.7579, 105.6413, "Vị Thanh (Hậu Giang cũ)"),
    ("VN-CM", 9.2940, 105.7216, "Bạc Liêu (cũ)"),
    # Miền Trung & Tây Nguyên merged centers
    ("VN-QTR", 17.4689, 106.6223, "Đồng Hới (Quảng Bình cũ)"),
    ("VN-DN", 15.8801, 108.3380, "Hội An (Quảng Nam cũ)"),
    ("VN-DN", 15.5736, 108.4740, "Tam Kỳ (Quảng Nam cũ)"),
    ("VN-QNG", 14.3497, 108.0005, "Kon Tum (cũ)"),
    ("VN-GL", 13.7829, 109.2197, "Quy Nhơn (Bình Định cũ)"),
    ("VN-DL", 13.0955, 109.3209, "Tuy Hòa (Phú Yên cũ)"),
    ("VN-KH", 11.5643, 108.9886, "Phan Rang (Ninh Thuận cũ)"),
    ("VN-KH", 11.9214, 109.1591, "Cam Ranh"),
    ("VN-LD", 12.0042, 107.6907, "Gia Nghĩa (Đắk Nông cũ)"),
    ("VN-LD", 10.9289, 108.1021, "Phan Thiết (Bình Thuận cũ)"),
    ("VN-LD", 11.5480, 107.8077, "Bảo Lộc"),
    # Miền Bắc merged centers
    ("VN-HN", 21.1380, 105.5050, "Sơn Tây"),
    ("VN-HN", 21.2180, 105.8040, "Sóc Sơn"),
    ("VN-HP", 20.9373, 106.3146, "Hải Dương (cũ)"),
    ("VN-BN", 21.2731, 106.1946, "Bắc Giang (cũ)"),
    ("VN-HY", 20.4463, 106.3366, "Thái Bình (cũ)"),
    ("VN-NB", 20.5435, 105.9122, "Phủ Lý (Hà Nam cũ)"),
    ("VN-NB", 20.4388, 106.1621, "Nam Định (cũ)"),
    ("VN-PT", 21.3089, 105.6049, "Vĩnh Yên (Vĩnh Phúc cũ)"),
    ("VN-PT", 20.8133, 105.3383, "Hòa Bình (cũ)"),
    ("VN-TQ", 22.8233, 104.9836, "Hà Giang (cũ)"),
    ("VN-LC", 21.7168, 104.8986, "Yên Bái (cũ)"),
    ("VN-TN", 22.1470, 105.8348, "Bắc Kạn (cũ)"),
    ("VN-QN", 21.5290, 107.9660, "Móng Cái"),
    ("VN-QN", 21.0350, 106.7730, "Uông Bí"),
)


def is_in_vietnam(lat: float, lon: float) -> bool:
    return (
        VIETNAM_BBOX["min_lat"] <= lat <= VIETNAM_BBOX["max_lat"]
        and VIETNAM_BBOX["min_lon"] <= lon <= VIETNAM_BBOX["max_lon"]
    )


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.asin(min(1.0, math.sqrt(a)))
    return 6371.0 * c


def nearest_province_detail(lat: float, lon: float) -> tuple[ProvinceProfile, float, str]:
    """Return (ProvinceProfile, distance_km, matched_area_label) using multi-anchor Haversine."""
    best_p = VIETNAM_PROVINCES[0]
    best_dist = float("inf")
    best_label = best_p.name

    for p in VIETNAM_PROVINCES:
        dist_km = _haversine_km(lat, lon, p.lat, p.lon)
        if dist_km < best_dist:
            best_dist = dist_km
            best_p = p
            best_label = p.name

    for code, a_lat, a_lon, area_label in PROVINCE_EXTRA_ANCHORS:
        prov = PROVINCE_BY_CODE.get(code)
        if not prov:
            continue
        dist_km = _haversine_km(lat, lon, a_lat, a_lon)
        if dist_km < best_dist:
            best_dist = dist_km
            best_p = prov
            best_label = area_label

    return best_p, round(best_dist, 2), best_label


def nearest_province(lat: float, lon: float) -> tuple[ProvinceProfile, float]:
    """Return nearest province profile and approximate distance in km (multi-anchor Haversine)."""
    prov, dist_km, _ = nearest_province_detail(lat, lon)
    return prov, dist_km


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

    # 2. Province names & district/city aliases (including former merged province names)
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
    "tuong chua kito": "VN-SG",
    "cau rong": "VN-DN",
    "cau vang": "VN-DN",
    "cau song han": "VN-DN",
    "bien my khe": "VN-DN",
    "ban dao son tra": "VN-DN",
    "pho co hoi an": "VN-DN",
    "chua cau": "VN-DN",
    "chua thien mu": "VN-HUE",
    "dai noi hue": "VN-HUE",
    "cau truong tien": "VN-HUE",
    "vinh ha long": "VN-QN",
    "cau bai chay": "VN-QN",
    "dinh fansipan": "VN-LC",
    "nha tho da sa pa": "VN-LC",
    "cot co lung cu": "VN-TQ",
    "deo ma pi leng": "VN-TQ",
    "thac ban gioc": "VN-CB",
    "ho xuan huong": "VN-LD",
    "quang truong lam vien": "VN-LD",
    "doi che cau dat": "VN-LD",
    "thap ba ponagar": "VN-KH",
    "cho noi cai rang": "VN-CT",
    "ben ninh kieu": "VN-CT",
    "mui ca mau": "VN-CM",
    "dao phu quoc": "VN-AG",
    "nui ba den": "VN-TNI",
}
