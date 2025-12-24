# Развертывание на Railway

## Подготовка проекта

Проект уже настроен для деплоя на Railway. Все необходимые файлы созданы:
- `railway.json` - конфигурация Railway
- `.railwayignore` - файлы, которые не нужно загружать
- `Dockerfile` - уже настроен для работы с переменной `PORT`

## Шаги для деплоя

### 1. Создайте аккаунт на Railway

1. Перейдите на https://railway.app
2. Зарегистрируйтесь через GitHub (рекомендуется) или email
3. Подтвердите email если требуется

### 2. Создайте новый проект

1. Нажмите "New Project"
2. Выберите "Deploy from GitHub repo" (если проект на GitHub)
   ИЛИ
   Выберите "Empty Project" и затем "Deploy from GitHub repo"

### 3. Подключите репозиторий GitHub

**Если проект еще не на GitHub:**

1. Создайте репозиторий на GitHub
2. Выполните в терминале:
```bash
cd Project
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/ВАШ_USERNAME/ВАШ_РЕПОЗИТОРИЙ.git
git push -u origin main
```

**Если проект уже на GitHub:**

1. В Railway выберите ваш репозиторий
2. Railway автоматически определит Dockerfile и начнет деплой

### 4. Настройте переменные окружения (опционально)

В Railway Dashboard:
1. Откройте ваш проект
2. Перейдите в "Variables"
3. Добавьте переменные (если нужно):

```
BASE_URL=https://ваш-проект.railway.app
```

**Примечание:** Railway автоматически предоставляет переменную `PORT`, она уже используется в коде.

### 5. Дождитесь завершения деплоя

Railway автоматически:
- Обнаружит Dockerfile
- Соберет образ
- Запустит контейнер
- Назначит публичный URL

### 6. Получите публичный URL

1. В Railway Dashboard откройте ваш сервис
2. Перейдите в "Settings" → "Networking"
3. Нажмите "Generate Domain" для получения публичного URL
4. Или используйте автоматически созданный домен вида: `ваш-проект.up.railway.app`

## Обновление переменной BASE_URL

После получения публичного URL:

1. Откройте "Variables" в Railway Dashboard
2. Добавьте переменную:
   ```
   BASE_URL=https://ваш-проект.up.railway.app
   ```
3. Railway автоматически перезапустит контейнер

## Проверка работы

После деплоя откройте в браузере:
- `https://ваш-проект.up.railway.app/index.html` - главная страница
- `https://ваш-проект.up.railway.app/admin.html` - админка

## Просмотр логов

В Railway Dashboard:
1. Откройте ваш сервис
2. Перейдите в "Deployments"
3. Выберите последний деплой
4. Нажмите "View Logs"

Или используйте Railway CLI:
```bash
railway logs
```

## Установка Railway CLI (опционально)

```bash
# Windows (PowerShell)
iwr https://railway.app/install.ps1 | iex

# Mac/Linux
curl -fsSL https://railway.app/install.sh | sh
```

После установки:
```bash
railway login
railway link  # подключить к проекту
railway up    # задеплоить
railway logs  # просмотр логов
```

## Важные замечания

1. **Данные**: Данные хранятся в файле `server/data/store.json` внутри контейнера. 
   При перезапуске контейнера данные сохраняются, но при удалении сервиса - теряются.
   
   Для постоянного хранения данных рекомендуется:
   - Использовать Railway Postgres (плагин)
   - Или использовать внешнюю БД (MongoDB Atlas, Supabase и т.д.)

2. **Email уведомления**: Сейчас email логируются в консоль. 
   Для реальной отправки email можно:
   - Использовать Railway SMTP плагин
   - Интегрировать SendGrid, Mailgun, или другой email сервис

3. **Загруженные файлы**: Файлы в `public/uploads` хранятся в контейнере.
   Для постоянного хранения используйте Railway Volume или внешнее хранилище (S3, Cloudinary).

## Troubleshooting

**Проблема: Контейнер не запускается**
- Проверьте логи в Railway Dashboard
- Убедитесь, что Dockerfile корректен
- Проверьте, что порт настроен через переменную PORT

**Проблема: Ссылки подтверждения email не работают**
- Убедитесь, что переменная BASE_URL установлена правильно
- Проверьте, что URL начинается с `https://`

**Проблема: Статические файлы не загружаются**
- Проверьте пути в коде (должны быть относительные `/css/`, `/js/`)
- Убедитесь, что все файлы скопированы в Dockerfile

## Полезные ссылки

- Railway Docs: https://docs.railway.app
- Railway Dashboard: https://railway.app/dashboard
- Railway Status: https://status.railway.app



