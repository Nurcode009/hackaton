import pandas as pd
import numpy as np
from datetime import datetime
import os

# Барлық клиенттерді жүктеу
clients = pd.read_csv('clients.csv')

# Әр клиент үшін деректерді талдау функциясы
def analyze_client_data(client_code, transactions_file, transfers_file):
    try:
        # Деректерді жүктеу
        transactions = pd.read_csv(transactions_file)
        transfers = pd.read_csv(transfers_file)
        
        client_transactions = transactions[transactions['client_code'] == client_code]
        client_transfers = transfers[transfers['client_code'] == client_code]
        
        # Шығыс талдауы
        category_spending = client_transactions.groupby('category')['amount'].sum().to_dict()
        
        # Саяхат шығынын есептеу
        travel_categories = ['Путешествия', 'Отели', 'Такси', 'АЗС']
        travel_spend = sum(category_spending.get(cat, 0) for cat in travel_categories)
        
        # Топ-категориялар
        top_categories = client_transactions.groupby('category')['amount'].sum().nlargest(3).index.tolist()
        
        # Кіріс-шығыс талдауы
        total_income = client_transfers[client_transfers['direction'] == 'in']['amount'].sum()
        total_spending = client_transfers[client_transfers['direction'] == 'out']['amount'].sum()
        cash_flow = total_income - total_spending
        
        # FX активтілігі
        fx_operations = client_transfers[client_transfers['type'].isin(['fx_buy', 'fx_sell'])]
        fx_activity = len(fx_operations) > 0
        
        # Онлайн шығыстар
        online_categories = ['Едим дома', 'Смотрим дома', 'Играем дома']
        online_spend = sum(category_spending.get(cat, 0) for cat in online_categories)
        
        return {
            'category_spending': category_spending,
            'travel_spend': travel_spend,
            'top_categories': top_categories,
            'cash_flow': cash_flow,
            'total_income': total_income,
            'total_spending': total_spending,
            'fx_activity': fx_activity,
            'online_spend': online_spend
        }
    except FileNotFoundError:
        # Файл жоқ болса, демо-деректер қолдану
        return generate_demo_data(client_code)

# Демо-деректер (нақты файлдар жоқ болған жағдайда)
def generate_demo_data(client_code):
    # Кездейсоқ деректер генерациялау
    np.random.seed(client_code)
    
    categories = ['Кафе и рестораны', 'Продукты питания', 'Такси', 'АЗС', 
                 'Одежда и обувь', 'Развлечения', 'Едим дома', 'Смотрим дома']
    
    category_spending = {cat: np.random.randint(50000, 300000) for cat in categories}
    
    return {
        'category_spending': category_spending,
        'travel_spend': np.random.randint(100000, 500000),
        'top_categories': np.random.choice(categories, 3, replace=False).tolist(),
        'cash_flow': np.random.randint(-100000, 200000),
        'total_income': np.random.randint(500000, 1500000),
        'total_spending': np.random.randint(400000, 1300000),
        'fx_activity': np.random.choice([True, False]),
        'online_spend': np.random.randint(50000, 200000)
    }

# Пайданы есептеу функциясы
def calculate_benefits(client_data, client_info):
    benefits = {}
    
    # 1. Карта для путешествий
    travel_categories = ['Путешествия', 'Отели', 'Такси', 'АЗС']
    travel_spend = sum(client_data['category_spending'].get(cat, 0) for cat in travel_categories)
    benefits['Карта для путешествий'] = 0.04 * min(travel_spend, 500000)  # Лимит 500000 ₸
    
    # 2. Премиальная карта
    premium_categories = ['Ювелирные украшения', 'Косметика и Парфюмерия', 'Кафе и рестораны']
    premium_spend = sum(client_data['category_spending'].get(cat, 0) for cat in premium_categories)
    
    # Кэшбэк деңгейін анықтау
    balance = client_info['avg_monthly_balance_KZT']
    if balance > 1000000:
        tier_cashback = 0.04
    elif balance > 500000:
        tier_cashback = 0.03
    else:
        tier_cashback = 0.02
        
    base_spend = sum(client_data['category_spending'].values())
    benefits['Премиальная карта'] = (tier_cashback * min(base_spend, 1000000)) + (0.04 * min(premium_spend, 300000))
    
    # 3. Кредитная карта
    online_spend = client_data['online_spend']
    top_categories_spend = sum(client_data['category_spending'].get(cat, 0) for cat in client_data['top_categories'][:3])
    benefits['Кредитная карта'] = 0.1 * (min(online_spend, 200000) + min(top_categories_spend, 300000))
    
    # 4. Обмен валют
    benefits['Обмен валют'] = 15000 if client_data['fx_activity'] else 0
    
    # 5. Кредит наличными
    benefits['Кредит наличными'] = abs(min(client_data['cash_flow'], 0)) * 0.15 if client_data['cash_flow'] < -50000 else 0
    
    # 6. Депозит мультивалютный
    benefits['Депозит мультивалютный'] = balance * 0.05 if client_data['fx_activity'] else 0
    
    # 7. Депозит сберегательный
    benefits['Депозит сберегательный'] = balance * 0.07
    
    # 8. Депозит накопительный
    benefits['Депозит накопительный'] = balance * 0.06
    
    # 9. Инвестиции
    benefits['Инвестиции'] = balance * 0.08 if balance > 1000000 else 0
    
    # 10. Золотые слитки
    benefits['Золотые слитки'] = balance * 0.04 if balance > 500000 else 0
    
    return benefits

# Хабарлама жасау функциясы
def generate_push_notification(client_info, product, client_data, benefits):
    name = client_info['name']
    product_benefit = benefits[product]
    
    if product == "Карта для путешествий":
        travel_spend = client_data['travel_spend']
        return f"{name}, у вас много поездок и путешествий. С тревел-картой вернули бы до {travel_spend*0.04:,.0f} ₸ кешбэком. Оформить карту?"
    
    elif product == "Премиальная карта":
        return f"{name}, как премиальный клиент вы можете получить повышенный кешбэк до 4% и эксклюзивные привилегии. Подключить сейчас."
    
    elif product == "Кредитная карта":
        cats = client_data['top_categories']
        cat_str = ", ".join(cats[:min(3, len(cats))])
        return f"{name}, ваши основные траты — {cat_str}. Кредитная карта даёт до 10% кешбэка в этих категориях. Оформить карту."
    
    elif product == "Обмен валют":
        return f"{name}, вы совершаете операции в валюте. С нашим сервисом обмена вы сэкономите на спреде. Настроить автопокупку."
    
    elif product == "Кредит наличными":
        return f"{name}, для покрытия финансовых потребностей можем предложить кредит наличными с выгодной ставкой. Узнать условия."
    
    elif product in ["Депозит сберегательный", "Депозит накопительный", "Депозит мультивалютный"]:
        return f"{name}, не храните деньги без движения! Откройте вклад под {7 if 'сберегательный' in product else 6}% годовых. Начать копить."
    
    elif product == "Инвестиции":
        return f"{name}, ваши средства могут работать эффективнее. Попробуйте инвестиции с профессиональной поддержкой. Открыть счёт."
    
    elif product == "Золотые слитки":
        return f"{name}, золото — надёжный способ сохранения капитала. Начните инвестировать в золотые слитки. Купить сейчас."
    
    return f"{name}, для вас есть специальное предложение! Получите выгоду до {product_benefit:,.0f} ₸. Подробнее."

# Негізгі код
results = []

for _, client in clients.iterrows():
    client_code = client['client_code']
    print(f"Анализируем клиента {client_code}: {client['name']}...")
    
    # Файл атын құру
    transactions_file = f'client_{client_code}_transactions_3m.csv'
    transfers_file = f'client_{client_code}_transfers_3m.csv'
    
    # Деректерді талдау
    client_data = analyze_client_data(client_code, transactions_file, transfers_file)
    
    # Пайданы есептеу
    benefits = calculate_benefits(client_data, client)
    
    # Ең үздік өнімді таңдау
    best_product = max(benefits.items(), key=lambda x: x[1])[0]
    
    # Хабарлама жасау
    push_message = generate_push_notification(client, best_product, client_data, benefits)
    
    # Нәтижеге қосу
    results.append({
        'client_code': client_code,
        'product': best_product,
        'push_notification': push_message
    })

# Нәтижені сақтау
results_df = pd.DataFrame(results)
results_df.to_csv('all_clients_recommendations.csv', index=False, encoding='utf-8')
print("Анализ завершен! Результаты сохранены в all_clients_recommendations.csv")

# Алғашқы 5 нәтижені көрсету
print("\nПервые 5 рекомендаций:")
for i, result in enumerate(results[:5]):
    print(f"{i+1}. Клиент {result['client_code']}: {result['product']}")
    print(f"   Сообщение: {result['push_notification']}")
    print()