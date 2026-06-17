from fastapi import APIRouter
from pydantic import BaseModel
import requests
import random
import json
import os
import matplotlib.colors as mcolors

THEMES_FILE = os.path.join(os.path.dirname(__file__), "theme.json")
with open(THEMES_FILE, "r", encoding="utf-8") as f:
    color = json.load(f)
with open("design_system.json", "r", encoding="utf-8") as f:
    DESIGN_SYSTEM = json.load(f)

LITERAL_HUES = DESIGN_SYSTEM["LITERAL_HUES"]
SPECIAL_TONES = DESIGN_SYSTEM["SPECIAL_TONES"]
FILTERS = DESIGN_SYSTEM["FILTERS"]
MODIFIERS = DESIGN_SYSTEM["MODIFIERS"]
MODIFIER_RULES = DESIGN_SYSTEM["MODIFIER_RULES"]

from model import UserInput

Main = APIRouter()

def get_theme_data(word: str):
    word = word.lower()
    for _, theme_data in color.items():
        for k in theme_data["keywords"]:
            if k == word:
                return theme_data
    return None

def hsv_to_hex(h, s, v):
    h = h % 1.0
    s = max(0.0, min(1.0, s)) 
    v = max(0.0, min(1.0, v)) 
    
    return mcolors.to_hex(mcolors.hsv_to_rgb([h, s, v])).upper()

def generate_palette(word: str):
    theme = get_theme_data(word)
    
    if theme:
        base_h = random.uniform(*theme["h_range"])
        base_s = random.uniform(*theme["s_range"])
        base_v = random.uniform(*theme["v_range"])
    else:
        base_h = random.uniform(0.0, 1.0)
        base_s = random.uniform(0.15, 1.0)
        base_v = random.uniform(0.85, 1.0)


    offsets = [0.0, 0.08, -0.08, 0.5, 0.0]
    palette = []
    
    for i, offset in enumerate(offsets):        
        range_s = random.uniform(-0.08, 0.08)
        range_v = random.uniform(-0.08, 0.08)
        
        h = base_h + offset
        
        if i in [1, 2]:
            s = (base_s * 0.9) + range_s
            v = (base_v * 0.9) + range_v
        elif i == 3:
            s = min(1.0, (base_s * 1.3) + range_s)
            v = min(1.0, (base_v * 1.1) + range_v)
        elif i == 4:
            s = min(0.01, (base_s * 0.2) + (range_s * 0.2))
            v = min(0.99, (base_v*1.7) + (range_v * 0.02))
        else:
            s = base_s + range_s
            v = base_v + range_v
            
        palette.append((h, s, v))        
    return palette

def apply_color_modifier(base_hsv: tuple, adj: str, slot_idx: int, mood_rule=None) -> str:
    h, s, v = base_hsv 
    
    if adj in SPECIAL_TONES:
        h, s, v = SPECIAL_TONES[adj] 
    
    elif adj in LITERAL_HUES:
        h = LITERAL_HUES[adj]
    
    elif adj in FILTERS:
        t = FILTERS[adj]
        s = min(t["s_limit"], s)
        v = t["v"]       
        
    elif adj in MODIFIERS:
        mod = MODIFIERS[adj]
        intensity = 0.3 if slot_idx in [3, 4] else 1.0
        
        if mod in MODIFIER_RULES:
            mh, ms, mv = MODIFIER_RULES[mod]
            h = (h + (mh * intensity)) % 1.0
            s = max(0.05, min(1.0, s + (ms * intensity))) 
            v = max(0.1,  min(1.0, v + (mv * intensity)))

    if mood_rule:
        if isinstance(mood_rule, str) and mood_rule in MODIFIER_RULES:
            mh, ms, mv = MODIFIER_RULES[mood_rule]
        elif isinstance(mood_rule, (list, tuple)) and len(mood_rule) == 3:
            mh, ms, mv = mood_rule
        else:
            mh, ms, mv = 0, 0, 0 
            
        h = (h + mh) % 1.0
        s = max(0.05, min(1.0, s + ms))
        v = max(0.1,  min(1.0, v + mv))

    return hsv_to_hex(h, s, v)

@Main.post("/recommend")
async def get_moodboard(data: UserInput):
    word = data.keyword.strip().lower()
    user_mood = data.mood.strip().lower()
    try:
        response = requests.get(f"https://api.datamuse.com/words?rel_jjb={word}", timeout=5)
        response.raise_for_status()
        word_list = response.json()
    except Exception as e:
        return {"error": f"API 호출 실패: {str(e)}"}
    
    if not word_list:
        return {"error": f"'{word}'에 어울리는 형용사를 찾지 못했어요. 다른 단어를 입력해보세요"}
        
    top_adjectives = [item["word"] for item in word_list[:5]]
    picked_colors = generate_palette(word)
    
    recommendations = []
    palette_idx = 0 
    
    for palette_idx, adj in enumerate(top_adjectives):
        color_idx = palette_idx % len(picked_colors)
        hsv_tuple = picked_colors[color_idx]
        if user_mood in MODIFIERS:
            mood_rule = MODIFIERS[user_mood] 
            
            color_hex = apply_color_modifier(hsv_tuple, adj, color_idx, mood_rule)
        else:
            color_hex = apply_color_modifier(hsv_tuple, adj, color_idx)
        recommendations.append({"adjective": adj, "color": color_hex})
        
    return {
        "keyword": word,
        "mood": user_mood,
        "recommendations": recommendations,
        "raw_data": word_list[:5]
    }
