import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    CallbackQuery
)
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.state import StatesGroup, State

from config import BOT_TOKEN, ADMIN_GROUP_ID, DRIVER_GROUP_ID


# ================= FSM =================

class RegisterState(StatesGroup):
    role = State()
    name = State()
    phone = State()

class TaxiOrder(StatesGroup):
    direction = State()
    region = State()
    date = State()
    people = State()


# ================= XOTIRA =================
USERS = {}
# user_id: {role, name, phone, approved}


# ================= KLAVIATURALAR =================

def role_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🧍 Yo‘lovchi")],
            [KeyboardButton(text="🚕 Haydovchi")]
        ],
        resize_keyboard=True
    )

def phone_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📞 Telefon raqamni yuborish", request_contact=True)]],
        resize_keyboard=True
    )

def passenger_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🚖 Taxi chaqirish")],
            [KeyboardButton(text="📦 Pochta yuborish")],
            [KeyboardButton(text="ℹ️ Ma’lumot")],
            [KeyboardButton(text="🏠 Asosiy menyu")]
        ],
        resize_keyboard=True
    )

def driver_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📥 Buyurtmalar")],
            [KeyboardButton(text="ℹ️ Ma’lumot")],
            [KeyboardButton(text="🏠 Asosiy menyu")]
        ],
        resize_keyboard=True
    )

def direction_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🟢 Vodiydan Vohaga")],
            [KeyboardButton(text="🔵 Vohadan Vodiyga")],
            [KeyboardButton(text="🏠 Asosiy menyu")]
        ],
        resize_keyboard=True
    )

def vodiy_regions():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Andijon"), KeyboardButton(text="Farg‘ona")],
            [KeyboardButton(text="Namangan")],
            [KeyboardButton(text="🏠 Asosiy menyu")]
        ],
        resize_keyboard=True
    )

def voha_regions():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Samarqand"), KeyboardButton(text="Buxoro")],
            [KeyboardButton(text="Navoiy"), KeyboardButton(text="Qarshi")],
            [KeyboardButton(text="🏠 Asosiy menyu")]
        ],
        resize_keyboard=True
    )

def people_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="1"), KeyboardButton(text="2")],
            [KeyboardButton(text="3"), KeyboardButton(text="4")],
            [KeyboardButton(text="🏠 Asosiy menyu")]
        ],
        resize_keyboard=True
    )


# ================= REKLAMA FON VAZIFASI =================

async def reklama_yuborish(bot: Bot):
    while True:
        await asyncio.sleep(10800)  # 3 soat

        ad_text = (
            "📢 E’LON\n\n"
            "🚕 Shaharlararo taxi xizmati\n"
            "📦 Pochta yuborish mavjud\n\n"
            "👉 Buyurtma berish uchun botdan foydalaning"
        )

        # 🧍 Yo‘lovchilarga (bot ichida)
        for uid, user in USERS.items():
            if user["role"] == "🧍 Yo‘lovchi":
                try:
                    await bot.send_message(uid, ad_text)
                except:
                    pass

        # 🚕 Haydovchilar guruhiga
        try:
            await bot.send_message(DRIVER_GROUP_ID, ad_text)
        except:
            pass


# ================= BOT =================

async def main():
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    # ---------- START ----------
    @dp.message(Command("start"))
    async def start_handler(message: Message, state: FSMContext):
        await state.clear()
        user = USERS.get(message.from_user.id)

        if user:
            if user["role"] == "🧍 Yo‘lovchi":
                await message.answer("🏠 Asosiy menyu:", reply_markup=passenger_menu())
            else:
                if not user.get("approved"):
                    await message.answer(
                        "⏳ Siz hali admin tomonidan tasdiqlanmagansiz.\n"
                        "Iltimos, kuting."
                    )
                else:
                    await message.answer("🏠 Asosiy menyu:", reply_markup=driver_menu())
        else:
            await message.answer("Kim sifatida foydalanasiz?", reply_markup=role_keyboard())
            await state.set_state(RegisterState.role)

    # ---------- REGISTRATSIYA ----------
    @dp.message(RegisterState.role)
    async def role_handler(message: Message, state: FSMContext):
        await state.update_data(role=message.text)
        await message.answer("Ismingizni kiriting:")
        await state.set_state(RegisterState.name)

    @dp.message(RegisterState.name)
    async def name_handler(message: Message, state: FSMContext):
        await state.update_data(name=message.text)
        await message.answer("Telefon raqamingizni yuboring:", reply_markup=phone_keyboard())
        await state.set_state(RegisterState.phone)

    @dp.message(RegisterState.phone, F.contact)
    async def phone_handler(message: Message, state: FSMContext):
        data = await state.get_data()
        uid = message.from_user.id

        USERS[uid] = {
            "role": data["role"],
            "name": data["name"],
            "phone": message.contact.phone_number,
            "approved": False
        }

        await state.clear()

        # ----- HAYDOVCHI -----
        if data["role"] == "🚕 Haydovchi":
            keyboard = InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(
                            text="✅ Tasdiqlash",
                            callback_data=f"approve_{uid}"
                        ),
                        InlineKeyboardButton(
                            text="❌ Rad etish",
                            callback_data=f"reject_{uid}"
                        )
                    ]
                ]
            )

            admin_text = (
                "🚕 YANGI HAYDOVCHI SO‘ROVI\n\n"
                f"👤 Ism: {data['name']}\n"
                f"📞 Telefon: {message.contact.phone_number}\n"
                f"🆔 Telegram ID: {uid}\n\n"
                "Qarorni tanlang:"
            )

            await bot.send_message(
                ADMIN_GROUP_ID,
                admin_text,
                reply_markup=keyboard
            )

            await message.answer(
                "⏳ So‘rovingiz adminga yuborildi.\n"
                "Tasdiqlanishini kuting."
            )
            return

        # ----- YO‘LOVCHI -----
        await message.answer("✅ Ro‘yxatdan o‘tdingiz!", reply_markup=passenger_menu())

    # ---------- ADMIN TUGMALARI ----------
    @dp.callback_query(F.data.startswith("approve_"))
    async def approve_driver(callback: CallbackQuery):
        uid = int(callback.data.split("_")[1])
        user = USERS.get(uid)

        if not user:
            await callback.answer("Foydalanuvchi topilmadi", show_alert=True)
            return

        user["approved"] = True

        await bot.send_message(
            uid,
            "✅ Tabriklaymiz!\n"
            "Siz haydovchi sifatida TASDIQLANDINGIZ 🚕",
            reply_markup=driver_menu()
        )

        await callback.message.edit_text(
            callback.message.text + "\n\n✅ TASDIQLANDI"
        )
        await callback.answer("Tasdiqlandi")

    @dp.callback_query(F.data.startswith("reject_"))
    async def reject_driver(callback: CallbackQuery):
        uid = int(callback.data.split("_")[1])
        user = USERS.get(uid)

        if not user:
            await callback.answer("Foydalanuvchi topilmadi", show_alert=True)
            return

        await bot.send_message(
            uid,
            "❌ Afsus.\n"
            "Siz haydovchi sifatida tasdiqlanmadingiz."
        )

        await callback.message.edit_text(
            callback.message.text + "\n\n❌ RAD ETILDI"
        )
        await callback.answer("Rad etildi")

    # ---------- TAXI (YO‘LOVCHI) ----------
    @dp.message(F.text == "🚖 Taxi chaqirish")
    async def taxi_start(message: Message, state: FSMContext):
        user = USERS.get(message.from_user.id)
        if not user or user["role"] != "🧍 Yo‘lovchi":
            return

        await message.answer("Yo‘nalishni tanlang:", reply_markup=direction_menu())
        await state.set_state(TaxiOrder.direction)

    @dp.message(TaxiOrder.direction)
    async def taxi_direction(message: Message, state: FSMContext):
        await state.update_data(direction=message.text)

        if "Vodiydan" in message.text:
            await message.answer("Voha viloyatini tanlang:", reply_markup=voha_regions())
        else:
            await message.answer("Vodiy viloyatini tanlang:", reply_markup=vodiy_regions())

        await state.set_state(TaxiOrder.region)

    @dp.message(TaxiOrder.region)
    async def taxi_region(message: Message, state: FSMContext):
        await state.update_data(region=message.text)
        await message.answer("Qachon borasiz?")
        await state.set_state(TaxiOrder.date)

    @dp.message(TaxiOrder.date)
    async def taxi_date(message: Message, state: FSMContext):
        await state.update_data(date=message.text)
        await message.answer("Necha kishi?", reply_markup=people_menu())
        await state.set_state(TaxiOrder.people)

    @dp.message(TaxiOrder.people)
    async def taxi_finish(message: Message, state: FSMContext):
        data = await state.get_data()
        user = USERS.get(message.from_user.id)

        if not user:
            await message.answer(
                "⚠️ Xatolik yuz berdi.\n"
                "Iltimos, /start bosib qaytadan boshlang."
            )
            await state.clear()
            return

        people = message.text

        text = (
            "🚖 YANGI TAXI BUYURTMA\n\n"
            f"📍 Yo‘nalish: {data.get('direction')} → {data.get('region')}\n"
            f"📅 Sana: {data.get('date')}\n"
            f"👥 Kishi: {people}\n\n"
            f"👤 Mijoz: {user.get('name')}\n"
            f"📞 Telefon: {user.get('phone')}"
        )

        # Guruhlarga yuborish
        await message.bot.send_message(ADMIN_GROUP_ID, text)
        await message.bot.send_message(DRIVER_GROUP_ID, text)

        # FOYDALANUVCHIGA JAVOB (BU ENDI 100% CHIQADI)
        await message.answer(
            "✅ Buyurtmangiz qabul qilindi!\n"
            "Haydovchilar bilan bog‘lanamiz 🚕",
            reply_markup=passenger_menu()
        )

        await state.clear()

    # ---------- POCHTA ----------
    @dp.message(F.text == "📦 Pochta yuborish")
    async def post_handler(message: Message):
        await message.answer(
            "📦 Pochta yuborish uchun so‘rovingiz adminga yuborildi.\n"
            "Tez orada haydovchi siz bilan bog‘lanadi.",
            reply_markup=passenger_menu()
        )

    # ---------- MA’LUMOT ----------
    @dp.message(F.text == "ℹ️ Ma’lumot")
    async def info_handler(message: Message):
        await message.answer("ℹ️ Taxi va pochta xizmatlari uchun bot.")

    # ---------- ASOSIY MENYU ----------
    @dp.message(F.text == "🏠 Asosiy menyu")
    async def main_menu_handler(message: Message, state: FSMContext):
        await state.clear()
        user = USERS.get(message.from_user.id)

        if user and user["role"] == "🧍 Yo‘lovchi":
            await message.answer("🏠 Asosiy menyu:", reply_markup=passenger_menu())
        elif user and user["role"] == "🚕 Haydovchi" and user.get("approved"):
            await message.answer("🏠 Asosiy menyu:", reply_markup=driver_menu())
        else:
            await message.answer("⏳ Tasdiqlanishni kuting.")

    # 🔔 REKLAMA ISHGA TUSHIRILADI
    asyncio.create_task(reklama_yuborish(bot))

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
