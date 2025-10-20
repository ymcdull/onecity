import pickle

pinyin_chinese_map = {}
add_tokens = []

with open('tmp_input/pinyin_map_1206.pkl', 'wb') as f:
    pickle.dump((pinyin_chinese_map, add_tokens), f)
