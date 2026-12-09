# Оперативний Ситуаційний Дашборд Морської Інфраструктури

Інтерактивний одноекранний (100vh no-scroll) оперативний дашборд для моніторингу підрозділів Ops-Reporting (КП МПРС та ДП АМПУ) та PortSecurity (Охорона портів, портових засобів та Реєстр конвенційних суден).

## Структура проєкту

- `src/app/page.tsx` - Головний макет 100vh (без прокрутки)
- `src/components/OpsReportingMPRS.tsx` - Оперативна звітність КП МПРС
- `src/components/OpsReportingAMPU.tsx` - Оперативна звітність ДП АМПУ
- `src/components/PortSecuritySection.tsx` - Стан охорони портів та Реєстр суден
- `src/components/ModalList.tsx` - Інтерактивні списки об'єктів
- `src/services/api.ts` - Сервіс підключення бази даних / API з автооновленням
- `src/types/dashboard.ts` - TypeScript інтерактивні інтерфейси

## Кроки для завантаження на GitHub

1. Ініціалізуйте git у папці проєкту:
   git init
   git add .
   git commit -m "Add operational dashboard"

2. Додайте ваш GitHub репозиторій та завантажте код:
   git remote add origin YOUR_GITHUB_REPOSITORY_URL
   git branch -M main
   git push -u origin main

## Локальний запуск

- `npm install`
- `npm run dev`
