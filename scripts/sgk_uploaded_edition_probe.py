"""Diagnostic only: coverage of extra source-derived cases, not a release gate.
Run from repository root: PYTHONPATH=. python scripts/sgk_uploaded_edition_probe.py
Nonempty configurations are candidates, NOT validated drawings.
No textbook pages, API calls or student data.
"""
from geometry_geogebra_v60 import construction_options,commands
from geometry_diagram_v57 import match_diagram
from interlesson_router_v56 import detect_linked_lessons
# Original concise mathematical test inputs based on observed examples, not full SGK text.
P = {
'B13 VD1 p84':'O là trung điểm của AB. Vẽ đường tròn (O; OA) và đoạn AB.',
'B13 LT1 p84':'Cho tam giác ABC vuông tại A. Vẽ BC và đường tròn đường kính BC.',
'B13 VDung1 p84':'Trong hệ tọa độ Oxy, vẽ A(3;0), B(-2;0), C(0;4) và đường tròn (O;3).',
'B13 VD2 p86':'Cho đường tròn (O) đường kính AB. Lấy M thuộc (O). N là điểm đối xứng với M qua O. P đối xứng với M qua AB.',
'B13 LT2 p86':'Cho đường tròn (O). Hai điểm A, B thuộc (O). Vẽ đường trung trực d của đoạn AB.',
'B14 HD p87':'Cho đường tròn (O; R). Vẽ dây AB không đi qua O. Nối OA, OB.',
'B14 VD1 p88':'Cho tứ giác ABCD có góc BAC và BDC đều bằng 90°. Vẽ BC.',
'B14 LT1 p88':'Cho đường tròn đường kính BC và A thuộc đường tròn. Vẽ tam giác ABC.',
'B14 VD2 p89':'Cho đường tròn (O). Trên đường tròn lấy ba điểm A, B, C. Nối OA, OB, OC, AB, BC, CA.',
'B14 VD3 p89':'Cho tam giác ABC vuông cân tại A nội tiếp đường tròn (O).',
'B14 LT2 p90':'Cho đường tròn (O) và điểm C thuộc (O). Đường trung trực của OC cắt (O) tại A và B.',
'B15 VD1 p91':'Cho đường tròn (O; 3 cm). A và B thuộc (O). Góc AOB = 120°. Tính độ dài hai cung AB.',
'B15 LT1 p92':'Vẽ cung tròn 40° của đường tròn bán kính 9 cm.',
'B15 VD2 p93':'Tính diện tích hình vành khuyên giữa hai đường tròn đồng tâm bán kính 3 m và 5 m.',
'B15 VD3 p94':'Vẽ hình quạt tròn bán kính 5 cm, độ dài cung 4π cm.',
'B15 TH p94':'Vẽ hình quạt tròn ứng với 40% diện tích hình tròn.',
'B15 LT2 p94':'Vẽ hình quạt tròn bán kính 4 cm có góc ở tâm 144°.',
'B15 VDung2 p94':'Vẽ năm đường tròn đồng tâm bán kính 5 cm, 10 cm, 15 cm, 20 cm, 30 cm.',
'LTC1 VD1 p96':'Cho tam giác ABC nhọn cân tại A, góc BAC = 40°. H, K là chân đường cao từ B, C. Vẽ đường tròn đường kính BC.',
'LTC1 VD2 p96':'Vẽ hình viên phân của đường tròn (O; R) với cung 90°.',
'B16 HD1 p99':'Cho đường thẳng a, H là chân đường vuông góc từ O xuống a. A thuộc tia OH. Vẽ ba trường hợp OH nhỏ hơn, bằng, lớn hơn OA.',
'B16 LT1 p100':'Cho đường thẳng a cách O 4 cm. Vẽ lần lượt các đường tròn (O; 3 cm), (O; 5 cm), (O; 4 cm).',
'B16 VD1 p101':'Cho dây AB của đường tròn (O) không qua tâm. Đường thẳng qua O vuông góc AB cắt tiếp tuyến tại A ở C.',
'B16 LT2 p101':'Cho hình vuông cạnh 6 cm, tâm I. Vẽ đường tròn (I; 3 cm).',
'B16 TH p101':'Cho đường thẳng a và điểm M ngoài a. Vẽ đường tròn tâm M tiếp xúc a.',
'B16 HD3 p101':'Cho đường tròn (O). M ở ngoài (O). Vẽ đường tròn đường kính MO cắt (O) tại A, B. Nối MA, MB.',
'B16 VD2 p102':'Cho hai tiếp tuyến MA và MB của đường tròn (O; 2 cm), A và B là tiếp điểm. MO = 4 cm.',
'B16 challenge p103':'Cho góc xMy, A thuộc tia Mx. Dựng đường tròn tâm O tiếp xúc hai cạnh góc, tiếp điểm trên Mx là A.',
'B17 VD1 p104':"Cho OO' = 5 cm. Vẽ hai đường tròn (O; 4 cm), (O'; 3 cm).",
'B17 LT1 p105':'Cho OI = 2 cm. So sánh vị trí của (O; 5 cm) với (I; 4 cm) và (I; 6 cm).',
'B17 VD2 p105':"Cho OO' = 5 cm. Vẽ hai đường tròn (O; 3 cm), (O'; 2 cm).",
'B17 LT2 p105':"Cho OO' = 3 cm. Vẽ hai đường tròn (O; 8 cm), (O'; 5 cm).",
'B17 VD3 p106':"Vẽ hai đường tròn (O; 3 cm), (O'; 5 cm) với OO' > 8 cm.",
'B17 LT3 p106':"Cho OO' = 2 cm. Vẽ hai đường tròn (O; 5 cm), (O'; r) với 0 < r < 3 cm.",
'LTC2 VD1 p108':"Hai đường tròn (O), (O') cắt nhau tại A và B. M đối xứng A qua O, N đối xứng A qua O'. Nối M, B, N.",
'LTC2 VD2 p108':"Hai đường tròn (O), (O') nằm ngoài nhau, không bằng nhau. d là tiếp tuyến chung ngoài tại A và B, cắt OO' tại P.",
}
# More diagram-only prompts; kept separate from the original 36-case baseline.
ADDITIONAL = {
    "H5.1":"Cho đường tròn (K). M nằm trên, N nằm trong và P nằm ngoài đường tròn (K).",
    "H5.6":"Cho đường tròn (K) đường kính MN và dây PQ.",
    **{f"H5.26 {i+1}":f"Cho đường tròn (K) và đường thẳng d {rel}." for i,rel in enumerate(("cắt nhau","tiếp xúc","không giao nhau"))},
    **{f"H5.32-36 {i+1}":f"Cho hai đường tròn (K) và (K') {rel}." for i,rel in enumerate(("cắt nhau","tiếp xúc ngoài","tiếp xúc trong","nằm ngoài nhau","không giao nhau và một đường tròn nằm trong đường tròn kia"))},
    "H5.42":"Vẽ hình chữ nhật ABCD. I và K lần lượt là trung điểm AB và CD. E là giao điểm của AK và DI; F là giao điểm của BK và CI. Vẽ bốn cung AB tâm K, BC tâm F, CD tâm I, DA tâm E.",
}
if __name__=='__main__':
    good=0
    for k,p in P.items():
        o=construction_options(p,match_diagram(p,detect_linked_lessons(p)['lessons']))
        good+=bool(o)
        print(k, ':', len(o), [(s.get('sgk_case'),s.get('natural_family'),s.get('analysis_source'),list(s.get('points',{}))) for s in o.values()])
    print('Nonempty:',good,'/',len(P))
