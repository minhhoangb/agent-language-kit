# Bảng mã lỗi: TIẾNG TÂY BAN NHA
Định dạng: `MÃ | area | mô tả ngắn`. AI chat CHỈ được dùng mã trong danh sách này, không bịa mã mới.
Với area grammar/punctuation/cohesion/style: đếm theo MÃ. Với area vocab/collocation/preposition/spelling: đếm theo cụm sai.

## Giống, mạo từ, hòa hợp, số nhiều
G-ART-GENDER      | grammar     | Sai giống của danh từ (el/la, el problema, la mano)
G-ART-MISSING     | grammar     | Thiếu mạo từ
G-ART-WRONG       | grammar     | Dùng thừa/sai mạo từ (el/un, lo)
G-AGREE-GENDER    | grammar     | Tính từ/mạo từ không khớp giống với danh từ
G-AGREE-NUMBER    | grammar     | Không khớp số (số ít/số nhiều)
G-PLURAL          | grammar     | Sai dạng số nhiều (-s/-es, đổi z->c)
G-PRONOUN-SUBJ    | grammar     | Dùng thừa hoặc thiếu đại từ chủ ngữ (tiếng Tây Ban Nha thường bỏ yo/tú)
G-PRONOUN-OBJ     | grammar     | Sai đại từ tân ngữ (lo/la/le, me/te/se) hoặc vị trí của nó
G-POSSESSIVE      | grammar     | Sai sở hữu (mi/mío, su)
G-COMPARATIVE     | grammar     | Sai so sánh hơn/nhất

## Ser/estar và động từ
G-SER-ESTAR       | grammar     | Nhầm ser và estar
G-HABER-TENER     | grammar     | Nhầm haber/tener/hay (hay, tengo que, hay que)
G-GUSTAR          | grammar     | Động từ kiểu gustar (me gusta/me gustan, chủ ngữ ngược)
G-VERB-CONJ       | grammar     | Chia động từ sai ngôi/số (thường quy tắc)
G-VERB-IRREG      | grammar     | Động từ bất quy tắc (ir, ser, tener, hacer, ...)
G-STEM-CHANGE     | grammar     | Đổi thân từ (e>ie, o>ue, e>i) hoặc dạng yo bất quy tắc
G-PRET-IMPERF     | grammar     | Nhầm pretérito và imperfecto
G-PERFECT         | grammar     | Sai pretérito perfecto (he comido) hoặc phân từ bất quy tắc
G-FUTURE-COND     | grammar     | Sai tương lai/điều kiện (futuro, condicional)
G-SUBJ-PRESENT    | grammar     | Quên hoặc sai subjuntivo hiện tại (quiero que + subj, es importante que...)
G-SUBJ-PAST       | grammar     | Sai subjuntivo quá khứ hoặc câu điều kiện với si
G-IMPERATIVE      | grammar     | Sai câu mệnh lệnh (afirmativo/negativo)
G-REFLEXIVE       | grammar     | Động từ phản thân (levantarse) hoặc vị trí đại từ
G-INF-GERUND      | grammar     | Nhầm nguyên mẫu và gerundio, hoặc sai cấu trúc estar + gerundio
G-PERSONAL-A      | grammar     | Thiếu "a" cá nhân trước tân ngữ chỉ người
G-PASSIVE         | grammar     | Sai câu bị động hoặc se bị động/vô nhân xưng
G-RELATIVE        | grammar     | Sai mệnh đề quan hệ (que, quien, cuyo)
G-NEGATION        | grammar     | Sai phủ định (no + động từ, phủ định kép nunca/nadie)
G-WORD-ORDER      | grammar     | Sai trật tự từ (tính từ trước/sau danh từ, đảo chủ-vị)
G-QUESTION        | grammar     | Sai câu hỏi (dấu hỏi, từ để hỏi, đảo ngữ)
G-CONJ            | grammar     | Sai liên từ, nối câu (run-on, câu cụt)
G-SUBJECT-MISSING | grammar     | Thiếu chủ ngữ hoặc động từ chính

## Giới từ, từ vựng
P-POR-PARA        | preposition | Nhầm por và para
P-PREP            | preposition | Sai giới từ khác (en/a, de/desde, a/hacia)
P-PREP-VERB       | preposition | Giới từ đi với động từ cố định (soñar con, pensar en, depender de)
V-COLLOC          | collocation | Sai cụm từ đi chung (hacer una pregunta, tomar una decisión)
V-WRONGWORD       | vocab       | Dùng sai từ, nhầm nghĩa
V-FALSEFRIEND     | vocab       | Dịch từng chữ từ tiếng Việt hoặc nhầm từ giống tiếng Anh (embarazada, actualmente, librería)
V-WORDFORM        | vocab       | Sai loại từ (éxito/exitoso)
V-REGISTER        | style       | Sai độ trang trọng (informal trong email xin việc)
V-TU-USTED        | style       | Nhầm tú và usted (hoặc vosotros/ustedes theo biến thể)

## Chính tả, dấu câu, liên kết
S-ACCENT          | spelling    | Thiếu hoặc sai dấu sắc á é í ó ú, ñ, ü (kể cả dấu phân biệt: sí/si, él/el)
S-TYPO            | spelling    | Gõ sai chính tả
S-SPELLING        | spelling    | Sai chính tả do không nhớ cách viết (b/v, c/s/z, h câm)
PU-INVERTED       | punctuation | Thiếu dấu ¿ ¡ mở đầu câu hỏi/cảm thán
PU-COMMA          | punctuation | Dấu phẩy
PU-CAPITAL        | punctuation | Viết hoa (tiếng Tây Ban Nha KHÔNG viết hoa thứ, tháng, tên ngôn ngữ, quốc tịch)
PU-OTHER          | punctuation | Dấu câu khác
C-LINKER          | cohesion    | Thiếu hoặc dùng sai từ nối (sin embargo, por lo tanto, además...)
