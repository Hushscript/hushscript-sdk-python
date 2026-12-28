"""Line breaking for captions, byte for byte the app's `captionLines.ts`, including scripts written
without spaces between words (Chinese, Japanese, Thai, Lao, Khmer, Burmese, Tibetan). A fixed rule
table (spec 6.2, "Caption lines"): change every copy together.
"""

from __future__ import annotations

import enum
import re
import sys
from dataclasses import dataclass
from typing import Final

type _Ranges = tuple[int, ...]

# JavaScript's whitespace (the set `\s` and `String.prototype.trim` use): it has U+FEFF and lacks
# U+0085 and the C0 separators that Python's `str.split()` treats as space.
JS_SPACE: Final = "".join(
    chr(code)
    for code in (
        *(9, 10, 11, 12, 13, 32, 0xA0, 0x1680),
        *range(0x2000, 0x200B),
        *(0x2028, 0x2029, 0x202F, 0x205F, 0x3000, 0xFEFF),
    )
)
_WORD: Final = re.compile(f"[^{re.escape(JS_SPACE)}]+")

# fmt: off
_HAN: Final[_Ranges] = (
    0x3005, 0x3007, 0x3400, 0x4DBF, 0x4E00, 0x9FFF, 0xF900, 0xFAFF, 0x20000, 0x3FFFF,
)
_HIRAGANA: Final[_Ranges] = (0x3041, 0x309F)
_KATAKANA: Final[_Ranges] = (0x30A0, 0x30FF, 0x31F0, 0x31FF, 0xFF66, 0xFF9F)
_CJK_MARKS: Final[_Ranges] = (0x3000, 0x3004, 0x3008, 0x303F, 0xFF01, 0xFF65)
# Drawn two columns wide: Han, kana, CJK punctuation, fullwidth forms and Hangul.
_WIDE: Final[_Ranges] = (
    0x1100, 0x11FF, 0x3000, 0x30FF, 0x3130, 0x318F, 0x31F0, 0x31FF, 0x3400, 0x4DBF, 0x4E00, 0x9FFF,
    0xAC00, 0xD7A3, 0xF900, 0xFAFF, 0xFF01, 0xFF60, 0x20000, 0x3FFFF,
)
# Vowels, tone marks and joiners drawn above, below or inside their base character.
_ZERO_WIDTH: Final[_Ranges] = (
    0x300, 0x36F, 0xE31, 0xE31, 0xE34, 0xE3A, 0xE47, 0xE4E, 0xEB1, 0xEB1, 0xEB4, 0xEBC,
    0xEC8, 0xECE, 0xF71, 0xF7E, 0xF80, 0xF84, 0xF90, 0xFBC, 0x102D, 0x1030, 0x1032, 0x1037,
    0x1039, 0x103A, 0x103D, 0x103E, 0x17B4, 0x17B5, 0x17B7, 0x17BD, 0x17C6, 0x17C6, 0x17C9, 0x17D3,
    0x17DD, 0x17DD, 0x200B, 0x200D, 0x3099, 0x309A, 0xFE00, 0xFE0F, 0xE0100, 0xE01EF,
)
_LOCAL_DIGITS: Final[_Ranges] = (
    0xE50, 0xE59, 0xED0, 0xED9, 0xF20, 0xF29, 0x1040, 0x1049, 0x17E0, 0x17E9,
)
_ATTACHED: Final[_Ranges] = (
    0x300, 0x36F, 0x200B, 0x200B, 0x200D, 0x200D, 0x3099, 0x309A, 0xFE00, 0xFE0F, 0xE0100, 0xE01EF,
)
# Thai, Lao, Khmer, Burmese, Tibetan: a block's position here is its number, counted from 1.
_STACKED: Final[_Ranges] = (
    0x0E00, 0x0E7F, 0x0E80, 0x0EFF, 0x1780, 0x17FF, 0x1000, 0x109F, 0x0F00, 0x0FFF,
)
# fmt: on
_THAI: Final = 1
_LAO: Final = 2
_KHMER: Final = 3
_BURMESE: Final = 4
_TIBETAN: Final = 5

_NO_LINE_START: Final = "、。，．,.！？!?：；:;」』）】〕〉》”’)]}…‥・ー〜～々ゝゞヽヾぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶ％%‰℃゛゜ｰﾞﾟｧｨｩｪｫｬｭｮｯ၊။།༎\"'"  # noqa: E501, RUF001
_NO_LINE_END: Final = "「『（【〔〈《“‘([{¥￥$\"'"  # noqa: RUF001
_CLAUSE_END: Final = "、。，．！？；：,.!?;:…」』）】〕〉》၊။།༎"  # noqa: RUF001
_ZH_BEFORE: Final = "和與与及或但而在從从對对把被將将讓让為为因如若並并也都就才是有會会可不"
_ZH_AFTER: Final = "的了"
# Connecting words a line should start with (`BEFORE`) or end with (`AFTER`), and words to keep
# whole (`KEEP`), some of which hold a connecting one. The Lao, Khmer and Burmese lists are the
# words that improved breaks most against ICU word boundaries on public text.
_TH_BEFORE: Final = "ที่ และ หรือ แต่ เพื่อ เพราะ ซึ่ง โดย จาก กับ ของ ใน เมื่อ ให้ ได้ ไม่ จะ ว่า เป็น คือ แล้ว ก็ จึง ถ้า หาก ด้วย สำหรับ ระหว่าง ตาม ถึง ต้อง สามารถ กำลัง ยัง เรา คุณ เขา ผม ฉัน นี้ นั้น ทุก"  # noqa: E501
_TH_AFTER: Final = "ครับ ค่ะ คะ นะ แล้ว"
_TH_KEEP: Final = "ระหว่าง เท่านั้น ดังนั้น ทั้งนั้น ที่สุด ที่อยู่ อย่างไร อะไร เมื่อไร ทำให้ กำหนด กำกับ สำรอง สำเร็จ สำคัญ จำกัด จำนวน จำเป็น ต้องการ ตำแหน่ง ดำเนิน คำสั่ง ว่าง ในขณะ ตัวอย่าง ความ การ"  # noqa: E501
_LO_BEFORE: Final = "ຂອງ ບໍ່ ແລະ ຜູ້ ປີ ໄດ້ ຖືກ ລາວ ໂດຍ ໄທ ນ້ຳ ຢູ່ ເຮົາ ວັນທີ ປະກວດ ທ່ານ ແມ່ນ ອັນ ໃຊ້ ເພື່ອ ພາສາ ທັງ ອີກ ເວລາ ພຣະ ປະເທດ ແລ້ວ ຊາວ ມະຫາ ດ້ານ ເມື່ອ ຈັດ ຕອນ ຕິດ ແຫ່ງ ຜ່ານ ທີ່ມີ ຕຳແໜ່ງ ໄດ້ຮັບ ຕ່າງໆ"  # noqa: E501
_LO_AFTER: Final = "ໃນ ຂອງ ແລະ ເປັນ ລາວ ໃຫ້ ປະເທດ ແມ່ນ ເມືອງ ມັນ ເຊິ່ງ ກັບ ພະເຈົ້າ ຕາມ ຖືກ ທ່ານ ໄປ ເມື່ອ ໄດ້ຮັບ ຄອງ ໃຊ້ ງານ ນ້ຳ ເຮົາ ເພື່ອ ສາມາດ ໜຶ່ງ ນັ້ນ ທີ່ມີ ຢູ່ໃນ ແຂວງ ເຂດ ຂ້າພະເຈົ້າ ຮຽນ ແບບ ຈັງຫວັດ ຈາກ ນີ້ ປະກວດ ເວລາ ສຽງ ເວົ້າ ເຮັດໃຫ້ ສົມເດັດ ອານາຈັກ ທີ່ສຸດ ສອງ ລະດັບ ຂ້ອຍ ຈຶ່ງ ໂລກ ໄທ ແລ້ວ ພວກເຂົາ"  # noqa: E501
_LO_KEEP: Final = "ຂອງ ການ ເມືອງ ປະເທດ ຈາກ ທາງ ໂດຍ ລາວ ຄອງ ບໍ່ໄດ້ ດ້ວຍ ພວກ ຕາເວັນອອກ ແມ່ນ ຫວຽດນາມ ສ່ວນ ປະກວດ ຕັ້ງ ນັ້ນ ຕ້ອງ ນະຄອນ ການປົກຄອງ ຫຼາຍ ລະຫວ່າງ ແຂວງ ຫຼວງ ຖືກ ຂຶ້ນ ສາມາດ ເຂດ ຕາມ ປະກອບ ສອງ ຢ່າງ ພວກເຂົາ ສະແດງ ທີ່ສຸດ ເຊິ່ງ ນະຄອນຫຼວງ ເສດຖະກິດ ກ່ອນ ຈັງຫວັດ ເພື່ອ ໜຶ່ງ ກອງ ການສຶກສາ ທ່ານ ຂ້າພະເຈົ້າ ຈຳນວນ ມະຫາວິທະຍາໄລ ສ້າງ ທາງການ ທີ່ຢູ່ ເຖິງ ເມື່ອ ຕ່າງປະເທດ ລວມ ຕອນ ເປັນການ ສຶກສາ ນ້ອຍ ໂຮງຮຽນ ບາງ ເດືອນ ໂລກ ພະເຈົ້າ ງານ ເຖິງແມ່ນວ່າ ແລ້ວ ສາທາລະນະລັດ ຊາດ ຂ້ອຍ ນອກຈາກນີ້ ປະກອບດ້ວຍ ບາງກອກ ເປັນຕົ້ນ ລັດຖະບານ ແບບ ຊີວິດ ການເມືອງ ເຄື່ອງ ປັດຈຸບັນ ທ່ອງທ່ຽວ ມະຫາ ວັນທີ ໃນຂະນະທີ່ ເກີດ ທາງທິດ ຮຽນ ປະຫວັດສາດ ສິ່ງ ເນື່ອງຈາກ ຮອບ ປະຊາຊົນ ແຫ່ງ ໃຫຍ່ ປະມານ ທິດຕາເວັນອອກ ນາງ ຕ້ອງການ ຍີ່ປຸ່ນ ພາສາ ຂະຫຍາຍ ມີການ ດັ່ງກ່າວ ພັດທະນາ ຕົ້ນ ທີ່ມີ ພາກ ອານາຈັກ ພື້ນທີ່ ເຊັ່ນ ພຣະ ສຸດທ້າຍ ນີ້ແມ່ນ ຜະລິດ ຕິດ ປະຊາທິປະໄຕ ເລື່ອງ ເຂົ້າຮ່ວມ ສູງສຸດ ເຢຍລະມັນ ຊາວ ອີກ ສົງຄາມ ອອກຈາກ ໃຫ້ເປັນ ໄດ້ຮັບ ເວລາ ອັງກິດ ກະຊວງ ຫຼັງຈາກ ທຸກ ຄິດ ຮອງ ບໍລິເວນ ອື່ນ ບ່ອນ ກອງທັບ ທຳອິດ ສູງ ບ້ານ ຕັ້ງແຕ່ ກ່ຽວກັບ ຄັ້ງ ຄວາມຄິດ ຫຼັງຈາກນັ້ນ"  # noqa: E501
_KM_BEFORE: Final = "បាន របស់ នៃ ដែល អ្នក យើង ត្រូវ ប្រទេស គឺ មិន ធ្វើ អាច កម្ពុជា ពួកគេ វៀតណាម និយាយ សម្រាប់ ដែរ ជាមួយ គាត់ ដ៏ ចង់ ឱ្យ គឺជា និង ថៃ តំបន់ ទាំងអស់ ដើម្បី គិត ថ្ងៃទី នូវ ផ្សេង ទទួល មនុស្ស សរសេរ កំពុង ភាសា ម្ចាស់ បង្ហាញ ជនជាតិ ប្តូរ ឡាវ ខ្លាំង គួរ ផ្តល់ ក្លាយជា អំពី ខាងត្បូង"  # noqa: E501
_KM_AFTER: Final = "បាន ដែល និង ខ្ញុំ យើង នេះ ហើយ នៃ របស់ ប្រទេស នៅក្នុង នឹង គាត់ អាច គេ គឺជា ត្រូវ នោះ ពួកគេ អោយ បង្កើត សម្រាប់ ប៉ុន្តែ នៅពេល ដ៏ និយាយ ទីក្រុង ដើម្បី ដល់ វៀតណាម ឱ្យ ទៀត ផ្នែក ព្រះអង្គ នូវ ប្រសិនបើ តំបន់ នាង ឲ្យ បំផុត គ្រប់គ្រង ចាប់ផ្តើម ប្រជាជន ក្លាយជា បន្ទាប់ពី ផ្តល់ សិក្សា ខេត្ត ផង រដ្ឋាភិបាល ដឹង"  # noqa: E501
_KM_KEEP: Final = "បាន របស់ ការ ដែល មាន និង ក្នុង ប្រទេស ហើយ មួយ អ្នក ត្រូវ យើង នៅក្នុង នឹង ដោយ វៀតណាម ពួកគេ កម្ពុជា មិន ជាមួយ ចំនួន អាច របស់ខ្ញុំ និយាយ ភាព សម្រាប់ ទទួល ទាំងអស់ បង្កើត លោក គាត់ ជនជាតិ នៅពេល មនុស្ស រដ្ឋាភិបាល បន្ទាប់មក គឺជា ឡើង សរសេរ ប្រជាជន តំបន់ ប្រសិនបើ ទៀត មិនបាន ដល់ បន្ទាប់ពី ត្រូវការ ជាមួយនឹង ចាប់ផ្តើម ភាគ ទីក្រុង គ្រប់គ្រង ក៏បាន ពិភពលោក ទំនាក់ទំនង កន្លែង បំផុត លេខ ត្រូវតែ ខាងជើង មួយចំនួន ខាងត្បូង ជាច្រើន ព្រះអង្គ ដើម្បី រហូតដល់ យ៉ាង តាម កម្មវិធី ដូចជា ត្រឹមត្រូវ កំពុង ដំបូង ខ្លួន ផ្សេងទៀត អោយ សហរដ្ឋអាមេរិក បង្ហាញ បូក ដំណើរការ បានទេ មានការ ប៉ុន្តែ ដែលគេ រយៈពេល ដោយសារ ប្រហែល ក្រុម នយោបាយ ការគ្រប់គ្រង ជាង កងទ័ព ភាគច្រើន វិទ្យាល័យ អាមេរិក បច្ចុប្បន្ន ដូចនេះ អន្តរជាតិ ក្នុងចំណោម ធ្វើការ ក្លាយជា បារាំង ដូច្នេះ កណ្តាល ដែរ ចង់ មានន័យថា ចូលរួម ប្រហែលជា ដឹង ខ្លួនឯង ភូមិ ក៏អាច ឃើញ ខ្មែរ គិត មុន សតវត្ស ជីវិត ចិន គ្រាន់តែ អារម្មណ៍ ឥឡូវ ផ្សេង មើល មិនមែន សំខាន់ បន្ត នាង អញ្ចឹង រឿង ខេត្ត សំរាប់ ដដែល ខាងកើត ទាំងនេះ បញ្ចូល ខ្មែរក្រហម ការសិក្សា ក្រោយមក ផ្លូវការ ជនជាតិភាគតិច ក្នុងរយៈពេល អង់គ្លេស"  # noqa: E501
_MY_BEFORE: Final = (
    "တယ် ကို တဲ့ ပါ တာ တို့ တွေ မယ် ဟာ ခဲ့ လို့ ပြီး ပဲ ရဲ့ ဘူး နိုင် ဖို့ တစ် နဲ့ ဒါ ထဲ ပေါ့ လိုက် သွား လည်း ကတော့ သူ အတွက် ရအောင် နေရာ"
)
_MY_AFTER: Final = "ပါ တွေ တာ ခဲ့ ရှိ ဆို ကို ကျွန်တော် တို့ မှာ လို့ လာ ပြီး တဲ့ ပြော သွား နဲ့ တယ် မှု ထား ကျွန်မ ခု ထဲ ချင် အဲဒီ နိုင် တော့ ခင်ဗျား များ ခြင်း မယ် မဟုတ် သူ့ ဖို့ လောက် နေရာ ရဲ့ ပဲ ခေါ် ဘက် မြင် ပေး လဲဆို ဘူး အရာ ရှင် ဘယ်လို"  # noqa: E501
_MY_KEEP: Final = "ကျွန်တော် လိုက်ပါ ကျွန်မ ဒါနဲ့ တစ်ခုခု ဒါပေမဲ့ မဟုတ် ခင်ဗျား အဲဒီ အတွက် ပထမ နောက်ပြီး နိုင်ငံ နေရာ ကတော့ အကြောင်း အလုပ် အခု ရအောင် အရာ အချိန် နံပါတ် ဘယ်လို ကျေးဇူးတင် ပါသည် ကြည့်ပါ စရာ တကယ် တကယ်လို့ ပါဝင် ပေးလိုက် အနေ အခြေခံ အမျိုးသမီး ဘာသာစကား အခါ အားလုံး အစား အခြေအနေ အမျိုး သူမ ဆရာ စကားလုံး"  # noqa: E501

# What a listed word says about a break: a connecting word starts or ends there, it is inside a word
# to keep whole, or next to one.
_PREFER: Final = 1
_KEEP: Final = 2
_EDGE: Final = 4


def _listed_words() -> dict[str, list[tuple[str, int, int, int]]]:
    """The lists by first character, each word with its marks for its start, inside and end. The
    scripts do not overlap, so the languages share one index."""
    words: dict[str, list[tuple[str, int, int, int]]] = {}
    for lists, start, inside, end in (
        ((_TH_BEFORE, _LO_BEFORE, _KM_BEFORE, _MY_BEFORE), _PREFER, 0, 0),
        ((_TH_AFTER, _LO_AFTER, _KM_AFTER, _MY_AFTER), 0, 0, _PREFER),
        ((_TH_KEEP, _LO_KEEP, _KM_KEEP, _MY_KEEP), _EDGE, _KEEP, _EDGE),
    ):
        for word in " ".join(lists).split(" "):
            words.setdefault(word[0], []).append((word, start, inside, end))
    return words


_WORDS: Final = _listed_words()

# Thai code points; Lao is encoded 0x80 above Thai in the same order.
_LAO_SHIFT: Final = 0x80
_TH_NEVER_STARTS: Final = frozenset((*range(0x0E2F, 0x0E3B), *range(0x0E45, 0x0E4F)))
_LAO_NEVER_STARTS: Final = _TH_NEVER_STARTS | frozenset(range(0x0E3B, 0x0E3E))
_TH_LEADING_VOWELS: Final = range(0x0E40, 0x0E45)
_TH_NEVER_ENDS: Final = frozenset((*_TH_LEADING_VOWELS, 0x0E31, 0x0E47))
_LAO_NEVER_ENDS: Final = _TH_NEVER_ENDS | {0x0E3B}
_TH_SARA_A: Final = 0x0E30
_TH_REPEAT: Final = 0x0E46
_TH_SILENCER: Final = 0x0E4C
_TH_VOWELS_UNDER_SILENCER: Final = range(0x0E34, 0x0E3A)

_ZWSP: Final = 0x200B
_ZWJ: Final = 0x200D
_KHMER_COENG: Final = 0x17D2
_KHMER_NEVER_STARTS: Final = frozenset((*range(0x17B4, 0x17D6), 0x17D7, 0x17DD))
_KHMER_STOPS: Final = frozenset((0x17D4, 0x17D5, 0x17D7))
_MY_VIRAMA: Final = 0x1039
_MY_ASAT: Final = 0x103A
_MY_DOT_BELOW: Final = 0x1037
_MY_NEVER_STARTS: Final = frozenset(
    (
        *range(0x102B, 0x103F),
        *range(0x1056, 0x105A),
        *range(0x105E, 0x1061),
        *range(0x1062, 0x1065),
        *range(0x1067, 0x106E),
        *range(0x1071, 0x1075),
        *range(0x1082, 0x108E),
        *range(0x108F, 0x1090),
        *range(0x109A, 0x109E),
    )
)
_TSHEG: Final = 0x0F0B
_TIBETAN_MARKS: Final = range(0x0F0B, 0x0F15)
_DIGITS: Final = frozenset((*range(0x30, 0x3A), *range(0xFF10, 0xFF1A)))

_SPACE_GRADE: Final = 6


def _char_class(ranges: _Ranges) -> str:
    return "".join(
        f"\\U{low:08x}-\\U{high:08x}" for low, high in zip(ranges[::2], ranges[1::2], strict=True)
    )


_WIDE_CHAR: Final = re.compile(f"[{_char_class(_WIDE)}]")
_STACKED_CHAR: Final = re.compile(f"[{_char_class(_STACKED)}]")
_ZERO_WIDTH_CHAR: Final = re.compile(f"[{_char_class(_ZERO_WIDTH)}]")
# Text with none of these breaks at spaces only and counts plain UTF-16 code units.
_NEEDS_RULES: Final = re.compile(
    f"[\\u200b{_char_class(_HAN + _HIRAGANA + _KATAKANA + _CJK_MARKS + _WIDE + _STACKED)}]"
)


def _in_ranges(code: int, ranges: _Ranges) -> bool:
    return any(low <= code <= high for low, high in zip(ranges[::2], ranges[1::2], strict=True))


def utf16_length(text: str) -> int:
    """The length JavaScript reports for `text`; a lone surrogate counts as one unit."""
    return len(text.encode("utf-16-le", "surrogatepass")) // 2


def _word_marks(text: str) -> list[int]:
    """What the listed words say about the break before each character."""
    marks = [0] * (len(text) + 1)
    for at, first in enumerate(text):
        for word, start, inside, end in _WORDS.get(first, ()):
            if text.startswith(word, at):
                marks[at] |= start
                for i in range(at + 1, at + len(word)):
                    marks[i] |= inside
                marks[at + len(word)] |= end
    return marks


def _word_grade(grade: int, marks: int) -> int:
    """The syllable's grade corrected by the words around it: never inside a kept word, best next to
    a connecting one, good at the edge of a kept one."""
    if grade in (0, 4, 5):
        return grade
    if marks & _KEEP:
        return 0
    if marks & _PREFER:
        return 4
    return max(grade, 3) if marks & _EDGE else grade


def _unspaced_block(code: int) -> int:
    """1 Thai, 2 Lao, 3 Khmer, 4 Burmese, 5 Tibetan, 0 anything else."""
    for block, (low, high) in enumerate(zip(_STACKED[::2], _STACKED[1::2], strict=True), _THAI):
        if low <= code <= high:
            return block
    return 0


def _thai_lao_grade(word: str, i: int, *, lao: bool) -> int:
    shift = _LAO_SHIFT if lao else 0

    def at(k: int) -> int:
        return ord(word[k]) - shift if k < len(word) else 0

    a, b, following = at(i - 1), at(i), at(i + 1)
    never_starts = _LAO_NEVER_STARTS if lao else _TH_NEVER_STARTS
    never_ends = _LAO_NEVER_ENDS if lao else _TH_NEVER_ENDS
    silenced = following == _TH_SILENCER or (
        at(i + 2) == _TH_SILENCER and following in _TH_VOWELS_UNDER_SILENCER
    )
    if b in never_starts or a in never_ends or silenced:
        grade = 0
    elif a == _TH_REPEAT:
        grade = 4
    elif b in _TH_LEADING_VOWELS:
        grade = 2 if a == _TH_SARA_A else 3
    else:
        grade = 3 if a == _TH_SILENCER else 1
    return grade


def _khmer_grade(a: int, b: int) -> int:
    if a == _KHMER_COENG or b in _KHMER_NEVER_STARTS:
        return 0
    return 5 if a in _KHMER_STOPS else 1


def _burmese_grade(word: str, i: int) -> int:
    if ord(word[i - 1]) == _MY_VIRAMA or ord(word[i]) in _MY_NEVER_STARTS:
        return 0
    following = [ord(char) for char in word[i + 1 : i + 3]]
    closes_previous = following[:1] in ([_MY_ASAT], [_MY_VIRAMA]) or following == [
        _MY_DOT_BELOW,
        _MY_ASAT,
    ]
    return 0 if closes_previous else 2


def _kind(code: int) -> int:
    """1 Han, 2 hiragana, 3 katakana, 0 anything else."""
    if _in_ranges(code, _HAN):
        return 1
    if _in_ranges(code, _HIRAGANA):
        return 2
    return 3 if _in_ranges(code, _KATAKANA) else 0


def _cjk_grade(a: int, b: int) -> int:  # noqa: PLR0911 - the reference's rule ladder
    before, after = _kind(a), _kind(b)
    clause_end = chr(a) in _CLAUSE_END
    if not before and not after:
        return 5 if clause_end and _in_ranges(a, _CJK_MARKS) else 0
    if clause_end:
        return 5
    if not before or not after:
        return 1 if a in _DIGITS else 3
    hiragana, katakana = 2, 3
    if before == hiragana:
        return 2 if after == hiragana else 4
    if before == katakana and after == katakana:
        return 1
    if after == hiragana:
        return 2
    han_pair = before == 1 and after == 1
    return 4 if han_pair and (chr(a) in _ZH_AFTER or chr(b) in _ZH_BEFORE) else 3


def _is_glued(a: int, b: int) -> bool:
    return (
        chr(b) in _NO_LINE_START
        or chr(a) in _NO_LINE_END
        or (_in_ranges(a, _LOCAL_DIGITS) and _in_ranges(b, _LOCAL_DIGITS))
    )


def _break_grade(word: str, i: int, marks: int) -> int:  # noqa: PLR0911 - the reference's rule ladder
    """How good a line break between `word[i - 1]` and `word[i]` is: 0 never, 5 best."""
    a, b = ord(word[i - 1]), ord(word[i])
    if _in_ranges(b, _ATTACHED) or a == _ZWJ:
        return 0
    if a == _ZWSP:
        return 5
    if _is_glued(a, b):
        return 0
    before, after = _unspaced_block(a), _unspaced_block(b)
    if not before and not after:
        return _cjk_grade(a, b)
    if word[i - 1] in _CLAUSE_END:
        return 5
    if before != after:
        return 3
    if before == _TIBETAN:
        return 3 if a == _TSHEG and b not in _TIBETAN_MARKS else 0
    if before in (_THAI, _LAO):
        grade = _thai_lao_grade(word, i, lao=before == _LAO)
    else:
        grade = _khmer_grade(a, b) if before == _KHMER else _burmese_grade(word, i)
    return _word_grade(grade, marks)


class _Script(enum.Enum):
    """The value is the characters per line (Netflix timed text guides: Chinese and Korean 16,
    Thai 35, English 42)."""

    WIDE = 16
    STACKED = 35
    OTHER = 42


def _script_of(chars: str) -> _Script:
    """The script that decides line length: the one a third or more of the characters belong to."""
    for script, pattern in ((_Script.WIDE, _WIDE_CHAR), (_Script.STACKED, _STACKED_CHAR)):
        if chars and len(pattern.findall(chars)) * 3 >= len(chars):
            return script
    return _Script.OTHER


@dataclass(frozen=True, slots=True)
class _Pieces:
    """The text cut at every place a line may break, one entry per unbreakable piece."""

    texts: list[str]
    grades: list[int]
    """The grade of the break in front of the piece."""
    widths: list[int]
    units: list[int]
    line_width: int

    def render(self, start: int, end: int) -> str:
        out = [self.texts[start]]
        for i in range(start + 1, end):
            if self.grades[i] == _SPACE_GRADE:
                out.append(" ")
            out.append(self.texts[i])
        return "".join(out)

    def line_end(self, start: int, max_chars: int) -> int:
        """End of the line starting at `start`: the best break in its second half (of
        `max_chars` when that is the shorter limit), else the last one that fits, else the end of
        the unbreakable word."""
        width = chars = last = best = best_grade = 0
        count = len(self.texts)
        for i in range(start, count + 1):
            grade = _SPACE_GRADE + 1 if i == count else self.grades[i]
            if i > start:
                if width > self.line_width or chars > max_chars:
                    return best or last or i
                last = i
                past_half = width * 2 >= self.line_width or chars * 2 >= max_chars
                if past_half and grade >= best_grade:
                    best, best_grade = i, grade
            if i == count:
                break
            space = 1 if i > start and grade == _SPACE_GRADE else 0
            width += space + self.widths[i]
            chars += space + self.units[i]
        return count


def _split(words: list[str]) -> tuple[list[str], list[int]]:
    texts: list[str] = []
    grades: list[int] = []
    for word in words:
        start, grade = 0, _SPACE_GRADE
        marks = _word_marks(word)
        for i in range(1, len(word)):
            following = _break_grade(word, i, marks[i])
            if following:
                texts.append(word[start:i])
                grades.append(grade)
                start, grade = i, following
        texts.append(word[start:])
        grades.append(grade)
    return texts, grades


def _width(piece: str, script: _Script) -> int:
    solid = _ZERO_WIDTH_CHAR.sub("", piece)
    return len(solid) + (len(_WIDE_CHAR.findall(solid)) if script is _Script.WIDE else 0)


def _pieces(text: str, words: list[str]) -> tuple[_Pieces, int]:
    """The pieces of `words`, and the characters a line of their script holds."""
    script = _Script.OTHER
    if _NEEDS_RULES.search(text) is None:
        texts, grades = words, [_SPACE_GRADE] * len(words)
    else:
        script = _script_of("".join(words))
        texts, grades = _split(words)
    units = [utf16_length(piece) for piece in texts]
    widths = units if script is _Script.OTHER else [_width(piece, script) for piece in texts]
    line_width = script.value * 2 if script is _Script.WIDE else script.value
    return _Pieces(texts, grades, widths, units, line_width), script.value


def wrap_into_cues(text: str, span_ms: int, max_lines: int, max_cue_ms: int) -> list[str]:
    """Splits `text`, spoken over `span_ms`, into cue texts of at most `max_lines` lines, breaking
    where the script allows. Speech too slow for full cues gets shorter ones, so that a cue's share
    of the span stays within `max_cue_ms`, but never below half a line. A word with no break in it
    keeps its own line, however long. Text without a word gives one empty cue."""
    words = _WORD.findall(text)
    if not words:
        return [""]
    pieces, line_chars = _pieces(text, words)
    total = utf16_length(" ".join(words))
    half_line = (line_chars + 1) // 2
    cue_chars = sys.maxsize
    if span_ms > max_cue_ms:
        cue_chars = max(half_line, total * max_cue_ms // span_ms)

    count = len(pieces.texts)
    cues: list[str] = []
    start = 0
    while start < count:
        lines: list[str] = []
        used = 0
        while start < count and len(lines) < max_lines:
            left = cue_chars - used - (1 if lines else 0)
            end = pieces.line_end(start, left)
            line = pieces.render(start, end)
            length = utf16_length(line)
            if lines and (length > left or (left < half_line and end < count)):
                break
            used += length + (1 if lines else 0)
            lines.append(line)
            start = end
        cues.append("\n".join(lines))
    return cues


_CJK_CHAR: Final = re.compile(f"[{_char_class(_HAN + _HIRAGANA + _KATAKANA + _CJK_MARKS)}]")


def join_utterances(first: str, second: str) -> str:
    """Joins two utterances of one speaker with a space, except between Chinese or Japanese
    characters."""
    if first and second and _CJK_CHAR.match(first[-1]) and _CJK_CHAR.match(second[0]):
        return first + second
    return f"{first} {second}"
