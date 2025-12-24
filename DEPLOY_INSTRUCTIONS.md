# 🚀 Инструкция по деплою на Railway

## Быстрый старт

### Шаг 1: Настройте Git (если еще не настроен)

```powershell
git config --global user.name "Ваше Имя"
git config --global user.email "ваш@email.com"
```

### Шаг 2: Закоммитьте изменения

```powershell
cd E:\Proect\Project
git add .
git commit -m "Complete project with mobile adaptation"
```

### Шаг 3: Создайте репозиторий на GitHub

1. Перейдите на https://github.com/new
2. Создайте новый репозиторий (например, `pharmacy-app`)
3. **НЕ** добавляйте README, .gitignore или лицензию (они уже есть)
4. Скопируйте URL репозитория (например: `https://github.com/ваш-username/pharmacy-app.git`)

### Шаг 4: Загрузите код на GitHub

```powershell
cd E:\Proect\Project
git branch -M main
git remote add origin https://github.com/ВАШ_USERNAME/ВАШ_РЕПОЗИТОРИЙ.git
git push -u origin main
```

**Замените `ВАШ_USERNAME` и `ВАШ_РЕПОЗИТОРИЙ` на ваши данные!**

### Шаг 5: Создайте проект на Railway

1. Перейдите на https://railway.app
2. Нажмите **"New Project"**
3. Выберите **"Deploy from GitHub repo"**
4. Авторизуйтесь через GitHub (если нужно)
5. Выберите ваш репозиторий `pharmacy-app`
6. Railway автоматически обнаружит Dockerfile и начнет деплой

### Шаг 6: Дождитесь завершения деплоя

Railway автоматически:
- Обнаружит Dockerfile
- Соберет Docker образ
- Запустит контейнер
- Назначит публичный URL

**Время деплоя:** обычно 2-5 минут

### Шаг 7: Получите публичный URL

1. В Railway Dashboard откройте ваш проект
2. Перейдите в **"Settings"** → **"Networking"**
3. Нажмите **"Generate Domain"**
4. Скопируйте полученный URL (например: `pharmacy-app-production.up.railway.app`)

### Шаг 8: Настройте переменную BASE_URL

1. В Railway Dashboard откройте ваш проект
2. Перейдите в **"Variables"**
3. Нажмите **"New Variable"**
4. Добавьте:
   - **Name:** `BASE_URL`
   - **Value:** `https://ваш-домен.up.railway.app` (используйте URL из шага 7)
5. Нажмите **"Add"**
6. Railway автоматически перезапустит контейнер

### Шаг 9: Проверьте работу

Откройте в браузере:
- `https://ваш-домен.up.railway.app/index.html` - главная страница
- `https://ваш-домен.up.railway.app/admin.html` - админка

## 🔍 Просмотр логов

Если что-то не работает:

1. В Railway Dashboard откройте ваш проект
2. Перейдите в **"Deployments"**
3. Выберите последний деплой
4. Нажмите **"View Logs"**

Ищите ошибки типа:
- `Cannot find module` - проблема с зависимостями
- `ENOENT` - файл не найден
- `Port already in use` - проблема с портом

## 📝 Обновление проекта

После изменений в коде:

```powershell
cd E:\Proect\Project
git add .
git commit -m "Описание изменений"
git push
```

Railway автоматически обнаружит изменения и перезапустит деплой!

## 🆘 Решение проблем

### Ошибка "There was an error deploying from source"

1. Проверьте логи в Railway Dashboard
2. Убедитесь что Dockerfile находится в корне проекта
3. Проверьте что все файлы закоммичены в Git
4. Убедитесь что `.gitignore` не исключает нужные файлы

### Сайт не открывается

1. Проверьте что деплой завершился успешно (зеленый статус)
2. Убедитесь что домен сгенерирован в Settings → Networking
3. Проверьте логи на наличие ошибок

### Email уведомления не работают

- Это нормально! Email логируются в консоль Railway
- Для реальной отправки нужно настроить SMTP (см. RAILWAY_DEPLOY.md)

## 💡 Полезные команды Railway CLI (опционально)

Установка CLI:
```powershell
# Windows
iwr https://railway.app/install.ps1 | iex
```

Использование:
```powershell
railway login
railway link  # подключить к проекту
railway up    # задеплоить
railway logs  # просмотр логов
```

## ✅ Чеклист перед деплоем

- [ ] Git настроен (user.name и user.email)
- [ ] Все файлы закоммичены
- [ ] Репозиторий создан на GitHub
- [ ] Код загружен на GitHub (`git push`)
- [ ] Аккаунт на Railway создан
- [ ] Проект создан на Railway
- [ ] Репозиторий подключен к Railway
- [ ] Деплой завершен успешно
- [ ] Домен сгенерирован
- [ ] BASE_URL установлен в Variables
- [ ] Сайт открывается в браузере

---

**Готово!** Ваш сайт теперь доступен в интернете! 🎉



