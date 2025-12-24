// Мобильное меню
document.addEventListener('DOMContentLoaded', () => {
  const topbar = document.querySelector('.topbar');
  const nav = document.querySelector('.nav');
  
  if (!topbar || !nav) return;
  
  // Создаем кнопку гамбургера
  const menuToggle = document.createElement('button');
  menuToggle.className = 'mobile-menu-toggle';
  menuToggle.setAttribute('aria-label', 'Открыть меню');
  menuToggle.innerHTML = '<span></span><span></span><span></span>';
  
  // Добавляем элементы на страницу
  topbar.appendChild(menuToggle);
  
  // Функция открытия/закрытия меню
  function toggleMenu() {
    const isOpening = !nav.classList.contains('active');
    nav.classList.toggle('active');
    menuToggle.classList.toggle('active');
    
    if (isOpening) {
      document.body.style.overflow = 'hidden';
    } else {
      document.body.style.overflow = '';
    }
  }
  
  // Обработчики событий
  menuToggle.addEventListener('click', (e) => {
    e.stopPropagation();
    e.preventDefault();
    toggleMenu();
  });
  
  // Закрываем меню при клике вне его (на фон страницы)
  document.addEventListener('click', (e) => {
    if (nav.classList.contains('active') && 
        !nav.contains(e.target) && 
        !menuToggle.contains(e.target) &&
        window.innerWidth <= 768) {
      toggleMenu();
    }
  });
  
  // Закрываем меню при клике на ссылку
  function handleNavClick(e) {
    const link = e.target.closest('a');
    if (!link) return;
    
    if (window.innerWidth <= 768 && nav.classList.contains('active')) {
      // Если это ссылка выхода, обрабатываем сразу
      if (link.getAttribute('href') === '#' || link.textContent.trim() === 'Выйти') {
        e.preventDefault();
        // Вызываем функцию выхода если она есть
        const clickHandler = link.onclick || (link.getAttribute('onclick') ? new Function(link.getAttribute('onclick')) : null);
        if (clickHandler) {
          clickHandler(e);
        }
        toggleMenu();
        return false;
      }
      
      // Для обычных ссылок закрываем меню с небольшой задержкой
      setTimeout(() => {
        if (nav.classList.contains('active')) {
          toggleMenu();
        }
      }, 150);
    }
  }
  
  // Обработчик кликов по ссылкам в меню
  nav.addEventListener('click', handleNavClick);
  
  // Также обновляем обработчики когда nav.js добавляет новые ссылки
  const originalUpdateNav = window.updateNavigation;
  if (originalUpdateNav) {
    window.updateNavigation = function() {
      originalUpdateNav();
      // Обработчики уже установлены через делегирование
    };
  }
  
  // Закрываем меню при изменении размера окна
  let resizeTimer;
  window.addEventListener('resize', () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => {
      if (window.innerWidth > 768) {
        nav.classList.remove('active');
        menuToggle.classList.remove('active');
        document.body.style.overflow = '';
      }
    }, 250);
  });
  
  // Закрываем меню при нажатии Escape
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && nav.classList.contains('active')) {
      toggleMenu();
    }
  });
});

