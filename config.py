"""
配置管理模組
"""
import os
from typing import Dict, Optional, List
from pydantic_settings import BaseSettings
from pydantic import Field
from dotenv import load_dotenv

# 載入環境變數
load_dotenv()


class Settings(BaseSettings):
    """應用程式配置"""
    
    # Discord 通知配置
    discord_webhook_url: str = Field(default="", env="DISCORD_WEBHOOK_URL")
    
    # 太平山訂位配置
    taiping_mountain_url: str = Field(
        default="https://tpsr.forest.gov.tw/TPSOrder/wSite/index.do?action=indexPage&mp=1",
        env="TAIPING_MOUNTAIN_URL"
    )
    taiping_mountain_room_type: List[str] = Field(
        default=["肖楠背包客房/床(男性專屬房)", "扁柏二人房", "二人房可加床","山毛櫸二人景觀房", "山毛櫸二人房"],
        env="TAIPING_MOUNTAIN_ROOM_TYPE"
    )
    
    # 饗饗訂位配置
    feastogether_store_id: str = Field(
        default="S2212290068",
        env="FEASTOGETHER_STORE_ID"
    )
    feastogether_phone: str = Field(default="", env="FEASTOGETHER_PHONE")
    feastogether_password: str = Field(default="", env="FEASTOGETHER_PASSWORD")
    feastogether_restaurant: str = Field(default="新莊饗饗", env="FEASTOGETHER_RESTAURANT")
    feastogether_dining_periods: List[str] = Field(
        default=["午餐", "晚餐"],
        env="FEASTOGETHER_DINING_PERIODS"
    )
    
    # ezTable 訂位配置
    eztable_restaurant_id: str = Field(
        default="17565",
        env="EZTABLE_RESTAURANT_ID"
    )
    eztable_people_count: int = Field(
        default=2,
        env="EZTABLE_PEOPLE_COUNT"
    )
    
    # 通用配置
    people_count: int = Field(default=2, env="PEOPLE_COUNT")
    selenium_timeout: int = Field(default=10, env="SELENIUM_TIMEOUT")
    selenium_headless: bool = Field(default=False, env="SELENIUM_HEADLESS")
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# 餐廳配置映射
RESTAURANT_CONFIGS = {
    "新莊饗饗": {
        "store_id": "S2212290068",
        "name": "新莊饗饗"
    },
    "天母旭集": {
        "store_id": "S2308240001", 
        "name": "天母旭集"
    },
    "UP": {
        "store_id": "S2507090001",
        "name": "URBAN PARADISE"
    },
}

# 用餐時段配置
DINING_PERIODS = {
    "午餐": "lunch",
    "下午茶": "tea", 
    "晚餐": "dinner"
}

# 創建全局配置實例
settings = Settings() 