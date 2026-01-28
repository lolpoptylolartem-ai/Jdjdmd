import asyncio
import logging
import json
import os
from datetime import datetime, timedelta
import random
import string

# Конфигурация
BOT_TOKEN = "8341194709:AAHHrGK3-ikv-ps5dtcAltSu9gIHC3cSyEc"
ADMIN_ID = 5000488732

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Глобальные переменные
users_db = {}
purchases_db = {}
transactions_db = {}
keys_db = {}
user_states = {}

# Загрузка данных
def load_data():
    global users_db, purchases_db, transactions_db, keys_db
    try:
        if os.path.exists('users.json'):
            with open('users.json', 'r') as f:
                users_db = json.load(f)
        if os.path.exists('purchases.json'):
            with open('purchases.json', 'r') as f:
                purchases_db = json.load(f)
        if os.path.exists('transactions.json'):
            with open('transactions.json', 'r') as f:
                transactions_db = json.load(f)
        if os.path.exists('keys.json'):
            with open('keys.json', 'r') as f:
                keys_db = json.load(f)
    except:
        users_db = {}
        purchases_db = {}
        transactions_db = {}
        keys_db = {}

def save_data():
    with open('users.json', 'w') as f:
        json.dump(users_db, f)
    with open('purchases.json', 'w') as f:
        json.dump(purchases_db, f)
    with open('transactions.json', 'w') as f:
        json.dump(transactions_db, f)
    with open('keys.json', 'w') as f:
        json.dump(keys_db, f)

def init_user(user_id, username):
    if str(user_id) not in users_db:
        users_db[str(user_id)] = {
            'username': username,
            'balance': 0,
            'created_at': str(datetime.now())
        }
        save_data()

def get_balance(user_id):
    user_id = str(user_id)
    if user_id in users_db:
        return users_db[user_id]['balance']
    return 0

def add_balance(user_id, amount):
    user_id = str(user_id)
    if user_id not in users_db:
        return False
    users_db[user_id]['balance'] += amount
    transaction_id = str(len(transactions_db) + 1)
    transactions_db[transaction_id] = {
        'user_id': user_id,
        'amount': amount,
        'type': 'deposit',
        'status': 'completed',
        'created_at': str(datetime.now())
    }
    save_data()
    return True

def create_purchase(user_id, product_type, days, price):
    purchase_id = str(len(purchases_db) + 1)
    purchases_db[purchase_id] = {
        'user_id': str(user_id),
        'product_type': product_type,
        'days': days,
        'price': price,
        'status': 'pending',
        'created_at': str(datetime.now())
    }
    save_data()
    return purchase_id

def get_pending_purchases():
    pending = []
    for purchase_id, purchase in purchases_db.items():
        if purchase['status'] == 'pending':
            pending.append((purchase_id, purchase))
    return pending

def complete_purchase_with_key(purchase_id, key_value):
    if purchase_id not in purchases_db:
        return False
    purchase = purchases_db[purchase_id]
    user_id = purchase['user_id']
    if users_db[user_id]['balance'] < purchase['price']:
        return False
    users_db[user_id]['balance'] -= purchase['price']
    purchases_db[purchase_id]['status'] = 'completed'
    purchases_db[purchase_id]['completed_at'] = str(datetime.now())
    purchases_db[purchase_id]['key'] = key_value
    key_id = str(len(keys_db) + 1)
    keys_db[key_id] = {
        'user_id': user_id,
        'purchase_id': purchase_id,
        'key_value': key_value,
        'product_type': purchase['product_type'],
        'days': purchase['days'],
        'created_at': str(datetime.now()),
        'expires_at': str(datetime.now() + timedelta(days=purchase['days']))
    }
    save_data()
    return True

async def make_request(method, params=None):
    import aiohttp
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    async with aiohttp.ClientSession() as session:
        async with session.post(url, json=params) as response:
            return await response.json()

async def send_message(chat_id, text, reply_markup=None):
    params = {'chat_id': chat_id, 'text': text, 'parse_mode': 'HTML'}
    if reply_markup:
        params['reply_markup'] = reply_markup
    return await make_request('sendMessage', params)

async def edit_message_text(chat_id, message_id, text, reply_markup=None):
    params = {'chat_id': chat_id, 'message_id': message_id, 'text': text, 'parse_mode': 'HTML'}
    if reply_markup:
        params['reply_markup'] = reply_markup
    return await make_request('editMessageText', params)

async def answer_callback_query(callback_query_id, text=None):
    params = {'callback_query_id': callback_query_id}
    if text:
        params['text'] = text
    return await make_request('answerCallbackQuery', params)

def get_main_menu_keyboard(is_admin=False):
    if is_admin:
        keyboard = {'inline_keyboard': [
            [{'text': '💳 Пополнить баланс', 'callback_data': 'admin_replenish'}],
            [{'text': '🔑 Выдать ключ', 'callback_data': 'admin_give_key'}],
            [{'text': '📊 Список пользователей', 'callback_data': 'admin_users_list'}],
            [{'text': '👤 Профиль', 'callback_data': 'profile'}]
        ]}
    else:
        keyboard = {'inline_keyboard': [
            [{'text': '🤖 Android NoNRoot', 'callback_data': 'android_nonroot'}],
            [{'text': '👤 Профиль', 'callback_data': 'profile'}],
            [{'text': '💳 Пополнить баланс', 'callback_data': 'replenish'}]
        ]}
    return keyboard

def get_android_menu_keyboard():
    return {'inline_keyboard': [
        [{'text': '📱 Zolo', 'callback_data': 'zolo_menu'}],
        [{'text': '📱 Dexo', 'callback_data': 'dexo_menu'}],
        [{'text': '🔙 Назад', 'callback_data': 'main_menu'}]
    ]}

def get_days_menu_keyboard(product_type):
    prices = {1: 70, 3: 180, 7: 270}
    buttons = []
    for days, price in prices.items():
        buttons.append([{'text': f'{days} день - {price} руб', 'callback_data': f'buy_{product_type}_{days}'}])
    buttons.append([{'text': '🔙 Назад', 'callback_data': 'android_nonroot'}])
    return {'inline_keyboard': buttons}

def get_confirm_keyboard(purchase_data):
    return {'inline_keyboard': [
        [{'text': '✅ Да, подтверждаю', 'callback_data': f'confirm_{purchase_data}'}],
        [{'text': '❌ Отмена', 'callback_data': 'android_nonroot'}]
    ]}

def get_profile_keyboard():
    return {'inline_keyboard': [
        [{'text': '💳 Пополнить баланс', 'callback_data': 'replenish'}],
        [{'text': '📋 Мои покупки', 'callback_data': 'my_purchases'}],
        [{'text': '🔙 Назад', 'callback_data': 'main_menu'}]
    ]}

def get_back_to_main_keyboard():
    return {'inline_keyboard': [[{'text': '🔙 В главное меню', 'callback_data': 'main_menu'}]]}

def get_admin_back_keyboard():
    return {'inline_keyboard': [[{'text': '🔙 В админ меню', 'callback_data': 'main_menu'}]]}

async def process_update(update):
    if 'message' in update:
        await process_message(update['message'])
    elif 'callback_query' in update:
        await process_callback_query(update['callback_query'])

async def process_message(message):
    if 'text' not in message:
        return
    user_id = message['from']['id']
    username = message['from'].get('username', '')
    text = message['text']
    init_user(user_id, username)
    
    if text == '/start':
        if user_id == ADMIN_ID:
            await send_message(user_id, '👑 Панель администратора', get_main_menu_keyboard(is_admin=True))
        else:
            await send_message(user_id, '🎉 Panel Vestnik\n\nДобро пожаловать!', get_main_menu_keyboard())
    elif str(user_id) in user_states:
        state = user_states[str(user_id)]
        
        if state['state'] == 'waiting_user_id':
            try:
                target_id = int(text)
                user_states[str(user_id)] = {
                    'state': 'waiting_amount', 
                    'target_user': target_id
                }
                await send_message(user_id, f'Пользователь ID: {target_id}\nВведите сумму:')
            except:
                await send_message(user_id, '❌ Неверный ID. Введите числовой ID:')
        
        elif state['state'] == 'waiting_amount':
            try:
                amount = int(text)
                target_id = state['target_user']
                if amount <= 0:
                    await send_message(user_id, '❌ Сумма должна быть положительной')
                    return
                if add_balance(target_id, amount):
                    balance = get_balance(target_id)
                    try:
                        await send_message(target_id, f'✅ Баланс пополнен на {amount} руб!\n💰 Баланс: {balance} руб')
                    except:
                        pass
                    await send_message(
                        user_id, 
                        f'✅ Баланс пользователя {target_id} пополнен на {amount} руб!\n💰 Новый баланс: {balance} руб', 
                        get_main_menu_keyboard(is_admin=True)
                    )
                else:
                    await send_message(user_id, '❌ Ошибка', get_main_menu_keyboard(is_admin=True))
                del user_states[str(user_id)]
            except:
                await send_message(user_id, '❌ Неверная сумма')
        
        elif state['state'] == 'waiting_purchase_id':
            try:
                purchase_id = text
                if purchase_id not in purchases_db:
                    await send_message(user_id, '❌ Покупка не найдена. Проверьте ID.')
                    return
                purchase = purchases_db[purchase_id]
                if purchase['status'] != 'pending':
                    await send_message(user_id, '❌ Эта покупка уже обработана.')
                    return
                user_states[str(user_id)] = {
                    'state': 'waiting_key_for_purchase',
                    'purchase_id': purchase_id,
                    'target_user': int(purchase['user_id'])
                }
                await send_message(user_id, f'🛒 Покупка #{purchase_id}\n👤 Пользователь: {purchase["user_id"]}\n📱 Продукт: {purchase["product_type"]}\n⏱ Дней: {purchase["days"]}\n💰 Цена: {purchase["price"]} руб\n\nВведите ключ для выдачи:')
            except:
                await send_message(user_id, '❌ Ошибка. Попробуйте снова.')
        
        elif state['state'] == 'waiting_key_for_purchase':
            key_value = text.strip()
            if not key_value:
                await send_message(user_id, '❌ Ключ не может быть пустым.')
                return
            
            purchase_id = state['purchase_id']
            target_user_id = state['target_user']
            
            if complete_purchase_with_key(purchase_id, key_value):
                purchase = purchases_db[purchase_id]
                product_name = 'Zolo' if purchase['product_type'] == 'zolo' else 'Dexo'
                
                try:
                    await send_message(
                        target_user_id,
                        f'🎉 Ваш ключ активирован!\n\n'
                        f'📱 Программа: {product_name}\n'
                        f'⏱ Срок: {purchase["days"]} дней\n'
                        f'🔑 Ключ: {key_value}\n\n'
                        f'Скопируйте ключ и используйте в программе.'
                    )
                except:
                    pass
                
                await send_message(
                    user_id,
                    f'✅ Ключ успешно выдан!\n\n'
                    f'👤 Пользователь: {target_user_id}\n'
                    f'🔑 Ключ: {key_value}\n'
                    f'📋 ID покупки: {purchase_id}',
                    get_main_menu_keyboard(is_admin=True)
                )
            else:
                await send_message(
                    user_id,
                    '❌ Ошибка при выдаче ключа. Возможно, у пользователя недостаточно средств.',
                    get_main_menu_keyboard(is_admin=True)
                )
            
            del user_states[str(user_id)]

async def process_callback_query(callback_query):
    data = callback_query['data']
    user_id = callback_query['from']['id']
    message_id = callback_query['message']['message_id']
    chat_id = callback_query['message']['chat']['id']
    init_user(user_id, callback_query['from'].get('username', ''))
    await answer_callback_query(callback_query['id'])
    
    if data == 'main_menu':
        if user_id == ADMIN_ID:
            await edit_message_text(chat_id, message_id, '👑 Панель администратора', get_main_menu_keyboard(is_admin=True))
        else:
            await edit_message_text(chat_id, message_id, '🎉 Panel Vestnik\n\nДобро пожаловать!', get_main_menu_keyboard())
    
    elif data == 'android_nonroot':
        await edit_message_text(chat_id, message_id, '🤖 Android NoNRoot\n\nВыберите программу:', get_android_menu_keyboard())
    
    elif data in ['zolo_menu', 'dexo_menu']:
        product_type = 'zolo' if data == 'zolo_menu' else 'dexo'
        product_name = 'Zolo' if product_type == 'zolo' else 'Dexo'
        await edit_message_text(chat_id, message_id, f'📱 {product_name}\n\nВыберите срок:', get_days_menu_keyboard(product_type))
    
    elif data.startswith('buy_'):
        parts = data.split('_')
        product_type = parts[1]
        days = int(parts[2])
        prices = {1: 70, 3: 180, 7: 270}
        price = prices.get(days, 0)
        product_name = 'Zolo' if product_type == 'zolo' else 'Dexo'
        balance = get_balance(user_id)
        
        if balance < price:
            await edit_message_text(
                chat_id, message_id, 
                f'❌ Недостаточно средств!\n\nСтоимость: {price} руб\nБаланс: {balance} руб\n\nПополните баланс.', 
                {'inline_keyboard': [[
                    {'text': '💳 Пополнить баланс', 'callback_data': 'replenish'},
                    {'text': '🔙 Назад', 'callback_data': f'{product_type}_menu'}
                ]]}
            )
            return
        
        await edit_message_text(
            chat_id, message_id, 
            f'⚠️ Подтвердите покупку:\n\n📱 Программа: {product_name}\n⏱ Срок: {days} день\n💰 Стоимость: {price} руб\n💳 Ваш баланс: {balance} руб\n\nПосле подтверждения {price} руб будут списаны.', 
            get_confirm_keyboard(f'{product_type}_{days}')
        )
    
    elif data.startswith('confirm_'):
        parts = data.split('_')
        product_type = parts[1]
        days = int(parts[2])
        prices = {1: 70, 3: 180, 7: 270}
        price = prices.get(days, 0)
        product_name = 'Zolo' if product_type == 'zolo' else 'Dexo'
        
        purchase_id = create_purchase(user_id, product_type, days, price)
        user_info = users_db[str(user_id)]
        
        admin_message = (
            f'🛒 Новая покупка!\n\n'
            f'👤 Пользователь: @{user_info["username"] or "без username"}\n'
            f'🆔 ID: {user_id}\n'
            f'📱 Программа: {product_name}\n'
            f'⏱ Дней: {days}\n'
            f'💰 Сумма: {price} руб\n'
            f'🔢 ID покупки: {purchase_id}'
        )
        
        try:
            await send_message(ADMIN_ID, admin_message)
        except:
            pass
        
        await edit_message_text(
            chat_id, message_id, 
            '✅ Покупка оформлена!\n\nАдминистратор получил уведомление. Ожидайте ключ.', 
            get_back_to_main_keyboard()
        )
    
    elif data == 'profile':
        user_info = users_db[str(user_id)]
        balance = user_info['balance']
        await edit_message_text(
            chat_id, message_id, 
            f'👤 Ваш профиль\n\n🆔 ID: {user_id}\n👤 Username: @{user_info["username"] or "не указан"}\n💰 Баланс: {balance} руб', 
            get_profile_keyboard()
        )
    
    elif data == 'my_purchases':
        user_purchases = []
        for purchase_id, purchase in purchases_db.items():
            if purchase['user_id'] == str(user_id):
                user_purchases.append((purchase_id, purchase))
        
        if user_purchases:
            text = '📋 Мои покупки:\n\n'
            for purchase_id, purchase in user_purchases[:10]:
                product_name = 'Zolo' if purchase['product_type'] == 'zolo' else 'Dexo'
                status = '✅ Выполнена' if purchase['status'] == 'completed' else '⏳ Ожидает'
                key_info = f'\n🔑 Ключ: {purchase.get("key", "ожидается")}' if purchase.get('key') else ''
                text += f'🛒 Покупка #{purchase_id}\n📱 {product_name} - {purchase["days"]} день\n💰 {purchase["price"]} руб\nСтатус: {status}{key_info}\n\n'
        else:
            text = '📭 У вас еще нет покупок.'
        
        await edit_message_text(chat_id, message_id, text, get_profile_keyboard())
    
    elif data == 'replenish':
        if user_id == ADMIN_ID:
            await answer_callback_query(callback_query['id'], 'Администратор не может пополнять баланс')
            return
        
        payment_info = (
            '💳 Пополнение баланса\n\n'
            'Для пополнения переведите средства на:\n'
            '➖➖➖➖➖➖➖➖➖\n'
            '📱 СБП/Карта: 2202 2002 2002 2002\n'
            '👤 Получатель: Иван Иванов\n'
            '➖➖➖➖➖➖➖➖➖\n\n'
            'После перевода отправьте скриншот администратору.'
        )
        
        await edit_message_text(chat_id, message_id, payment_info, get_back_to_main_keyboard())
    
    elif data == 'admin_replenish':
        user_states[str(user_id)] = {'state': 'waiting_user_id'}
        await edit_message_text(
            chat_id, message_id, 
            '👑 Пополнение баланса\n\nВведите ID пользователя:', 
            get_admin_back_keyboard()
        )
    
    elif data == 'admin_give_key':
        user_states[str(user_id)] = {'state': 'waiting_purchase_id'}
        await edit_message_text(
            chat_id, message_id, 
            '🔑 Выдать ключ\n\nВведите ID покупки (указан в уведомлении):', 
            get_admin_back_keyboard()
        )
    
    elif data == 'admin_users_list':
        if not users_db:
            await edit_message_text(chat_id, message_id, '📭 Нет пользователей.', get_admin_back_keyboard())
            return
        
        text = '📊 Список пользователей:\n\n'
        count = 0
        for uid, user in list(users_db.items())[:30]:
            count += 1
            text += f'{count}. @{user["username"] or "нет username"}\n   🆔 ID: {uid}\n   💰 Баланс: {user["balance"]} руб\n   ➖➖➖➖➖\n'
        
        if count == 30:
            text += '\n⚠️ Показано 30 пользователей'
        
        if len(text) > 4000:
            parts = [text[i:i+4000] for i in range(0, len(text), 4000)]
            for i, part in enumerate(parts):
                if i == 0:
                    await edit_message_text(chat_id, message_id, part, get_admin_back_keyboard())
                else:
                    await send_message(chat_id, part)
        else:
            await edit_message_text(chat_id, message_id, text, get_admin_back_keyboard())

async def get_updates(offset=None):
    params = {'timeout': 30}
    if offset:
        params['offset'] = offset
    result = await make_request('getUpdates', params)
    if result.get('ok'):
        return result['result']
    return []

async def main():
    load_data()
    logger.info("Бот запущен...")
    offset = None
    while True:
        try:
            updates = await get_updates(offset)
            for update in updates:
                offset = update['update_id'] + 1
                await process_update(update)
        except Exception as e:
            logger.error(f"Ошибка: {e}")
            await asyncio.sleep(5)

if __name__ == "__main__":
    if not os.path.exists('users.json'):
        with open('users.json', 'w') as f:
            f.write('{}')
    if not os.path.exists('purchases.json'):
        with open(purchases.json, w) as f:
            f.write('{}')
    if not os.path.exists('transactions.json'):
        with open('transactions.json', 'w') as f:
            f.write('{}')
    if not os.path.exists('keys.json'):
        with open('keys.json', 'w') as f:
            f.write('{}')
    
    asyncio.run(main())