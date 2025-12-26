#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Консольное приложение для получения статистики по твиттеру
Можно запускать независимо от веб-сервера
"""

from datetime import datetime, date
from sqlalchemy import func, desc
from app import app
from models import db, User, Tweet, Reply


def print_separator():
    """Печать разделителя"""
    print("=" * 60)


def print_header(text):
    """Печать заголовка"""
    print_separator()
    print(f"  {text}")
    print_separator()


def get_daily_stats():
    """Статистика за текущий день"""
    today = date.today()
    today_start = datetime.combine(today, datetime.min.time())
    today_end = datetime.combine(today, datetime.max.time())
    
    # Общее количество твитов за день
    tweets_count = Tweet.query.filter(
        Tweet.created_at >= today_start,
        Tweet.created_at <= today_end
    ).count()
    
    # Количество активных пользователей за день
    active_users = db.session.query(func.count(func.distinct(Tweet.user_id))).filter(
        Tweet.created_at >= today_start,
        Tweet.created_at <= today_end
    ).scalar()
    
    # Самый активный пользователь дня
    most_active = db.session.query(
        User.username,
        func.count(Tweet.id).label('tweet_count')
    ).join(Tweet).filter(
        Tweet.created_at >= today_start,
        Tweet.created_at <= today_end
    ).group_by(User.id, User.username).order_by(desc('tweet_count')).first()
    
    print_header(f"СТАТИСТИКА ЗА {today.strftime('%d.%m.%Y')}")
    print(f"\n📊 Общее количество твитов: {tweets_count}")
    print(f"👥 Количество активных пользователей: {active_users}")
    
    if most_active:
        print(f"🏆 Самый активный пользователь: {most_active.username} ({most_active.tweet_count} твитов)")
    else:
        print("🏆 Самый активный пользователь: нет данных")
    
    print()


def get_general_stats():
    """Общая статистика"""
    # Общее количество твитов
    total_tweets = Tweet.query.count()
    
    # Общее количество пользователей
    total_users = User.query.count()
    
    # Среднее количество твитов на пользователя
    avg_tweets = round(total_tweets / total_users, 2) if total_users > 0 else 0
    
    # Топ-5 самых активных пользователей
    top_users = db.session.query(
        User.username,
        func.count(Tweet.id).label('tweet_count')
    ).join(Tweet).group_by(User.id, User.username).order_by(
        desc('tweet_count')
    ).limit(5).all()
    
    print_header("ОБЩАЯ СТАТИСТИКА")
    print(f"\n📝 Общее количество твитов: {total_tweets}")
    print(f"👥 Общее количество пользователей: {total_users}")
    print(f"📈 Среднее количество твитов на пользователя: {avg_tweets}")
    
    print("\n🏆 ТОП-5 САМЫХ АКТИВНЫХ ПОЛЬЗОВАТЕЛЕЙ:")
    if top_users:
        for i, (username, tweet_count) in enumerate(top_users, 1):
            print(f"   {i}. {username}: {tweet_count} твитов")
    else:
        print("   Нет данных")
    
    print()


def main():
    """Главная функция"""
    with app.app_context():
        print("\n" + "=" * 60)
        print("  КОНСОЛЬНОЕ ПРИЛОЖЕНИЕ ДЛЯ СТАТИСТИКИ МИНИ-ТВИТТЕР")
        print("=" * 60 + "\n")
        
        # Статистика за день
        get_daily_stats()
        
        # Общая статистика
        get_general_stats()
        
        print_separator()
        print("  Статистика успешно получена!")
        print_separator()
        print()


if __name__ == '__main__':
    main()

