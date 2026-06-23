"""
通知服務模組
"""
import requests
from typing import Optional
from loguru import logger
from config import settings


class NotificationService:
    """通知服務類"""
    
    def __init__(self, webhook_url: Optional[str] = None):
        """
        初始化通知服務
        
        Args:
            webhook_url: Discord Webhook URL，如果為 None 則使用配置中的 URL
        """
        self.webhook_url = webhook_url or settings.discord_webhook_url
        if not self.webhook_url:
            logger.warning("Discord Webhook URL 未設置，通知功能將被禁用")
    
    def send_discord_notification(self, message: str) -> bool:
        """
        發送 Discord 通知
        
        Args:
            message: 要發送的消息
            
        Returns:
            bool: 發送是否成功
        """
        if not self.webhook_url:
            logger.warning("無法發送 Discord 通知：Webhook URL 未設置")
            return False
        
        headers = {
            "Content-Type": "application/json",
        }
        payload = {
            "content": message,
            "username": "訂位機器人",
            "avatar_url": "https://cdn.discordapp.com/attachments/123456789/bot-avatar.png"
        }
        
        try:
            response = requests.post(self.webhook_url, json=payload, headers=headers, timeout=10)
            response.raise_for_status()
            
            if response.status_code == 204:
                logger.info("Discord 通知發送成功")
                return True
            else:
                logger.error(f"Discord 通知發送失敗，狀態碼：{response.status_code}")
                return False
                
        except requests.exceptions.RequestException as e:
            logger.error(f"發送 Discord 通知時發生錯誤：{e}")
            return False
    
    def send_reservation_notification(
        self, 
        restaurant_name: str, 
        date: str, 
        weekday: str, 
        times: list, 
        additional_info: str = ""
    ) -> bool:
        """
        發送訂位通知
        
        Args:
            restaurant_name: 餐廳名稱
            date: 日期
            weekday: 星期
            times: 可訂位時間列表
            additional_info: 額外信息
            
        Returns:
            bool: 發送是否成功
        """
        times_str = ", ".join(times) if isinstance(times, list) else str(times)
        message = f"🍽️ **{restaurant_name}** 有可用訂位！\n📅 **日期**：{date} ({weekday})\n⏰ **時間**：{times_str}"
        
        if additional_info:
            message += f"\n📝 **備註**：{additional_info}"
        
        return self.send_discord_notification(message)


# 創建全局通知服務實例
notification_service = NotificationService() 