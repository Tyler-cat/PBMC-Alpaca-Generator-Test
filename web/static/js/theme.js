// 主题管理器 - 处理深色/浅色模式切换
// 支持浏览器设置同步和手动切换

class ThemeManager {
    constructor() {
        this.currentTheme = 'dark'; // 默认夜间模式
        this.actualTheme = 'dark'; // 实际应用的主题，固定为深色
        this.observers = [];
        this.init();
    }
    
    init() {
        // 强制设置为深色模式
        this.loadThemeFromStorage();
        
        // 应用主题
        this.applyTheme();
        
        // 不创建主题切换按钮，因为只有夜间模式
        // this.createThemeToggle();
    }
    
    loadThemeFromStorage() {
        // 强制设置为深色模式，忽略存储的设置
        this.currentTheme = 'dark';
        this.actualTheme = 'dark';
    }
    
    setupSystemThemeListener() {
        // 不需要监听系统主题变化，因为只使用深色模式
    }
    
    updateActualTheme() {
        // 强制设置为深色模式
        this.actualTheme = 'dark';
    }
    
    applyTheme() {
        this.updateActualTheme();
        
        const body = document.body;
        const html = document.documentElement;
        
        // 移除所有主题类
        body.classList.remove('theme-light', 'theme-dark');
        html.removeAttribute('data-theme');
        
        // 强制应用深色主题
        body.classList.add('theme-dark');
        html.setAttribute('data-theme', 'dark');
        
        // 通知观察者
        this.notifyObservers(this.actualTheme, this.currentTheme);
        
        // 触发自定义事件
        document.dispatchEvent(new CustomEvent('themeChanged', {
            detail: { 
                actualTheme: this.actualTheme, 
                userTheme: this.currentTheme 
            }
        }));
    }
    
    createThemeToggle() {
        // 不创建主题切换按钮，因为只有夜间模式
    }
    
    updateToggleIcon() {
        // 不需要更新切换按钮图标
    }
    
    getToggleTitle() {
        return 'Dark Mode';
    }
    
    toggleTheme() {
        // 不允许切换主题，保持深色模式
    }
    
    setTheme(theme) {
        // 不允许设置其他主题，强制深色模式
        console.log('Theme switching disabled - using dark mode only');
    }
    
    showThemeChangeNotification(oldTheme, newTheme) {
        // 不显示主题切换通知
    }
    
    getCurrentTheme() {
        return 'dark';
    }
    
    getActualTheme() {
        return 'dark';
    }
    
    isSystemDarkMode() {
        return true; // 始终返回true，因为我们只使用深色模式
    }
    
    addObserver(callback) {
        this.observers.push(callback);
    }
    
    removeObserver(callback) {
        const index = this.observers.indexOf(callback);
        if (index > -1) {
            this.observers.splice(index, 1);
        }
    }
    
    notifyObservers(actualTheme, userTheme) {
        this.observers.forEach(callback => {
            try {
                callback(actualTheme, userTheme);
            } catch (error) {
                console.error('Error in theme change observer:', error);
            }
        });
    }
    
    // 获取主题相关的CSS变量值
    getCSSVariable(name) {
        return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    }
    
    // 动态设置CSS变量
    setCSSVariable(name, value) {
        document.documentElement.style.setProperty(name, value);
    }
    
    // 获取当前主题的颜色配置
    getThemeColors() {
        return {
            primary: this.getCSSVariable('--primary-color'),
            secondary: this.getCSSVariable('--secondary-color'),
            success: this.getCSSVariable('--success-color'),
            warning: this.getCSSVariable('--warning-color'),
            danger: this.getCSSVariable('--danger-color'),
            info: this.getCSSVariable('--info-color'),
            background: this.getCSSVariable('--bg-primary'),
            text: this.getCSSVariable('--text-primary'),
            border: this.getCSSVariable('--border-color')
        };
    }
}
}

// 集成国际化支持
class IntegratedThemeManager extends ThemeManager {
    constructor() {
        super();
        this.setupI18nIntegration();
    }
    
    setupI18nIntegration() {
        // 监听语言变化，更新主题按钮标题
        if (typeof window.i18n !== 'undefined') {
            window.i18n.addObserver(() => {
                this.updateToggleIcon();
            });
        }
        
        // 监听i18n加载完成
        document.addEventListener('DOMContentLoaded', () => {
            setTimeout(() => {
                this.updateToggleIcon();
            }, 100);
        });
    }
}

// 创建全局实例
const themeManager = new IntegratedThemeManager();

// 页面加载完成后确保主题正确应用
document.addEventListener('DOMContentLoaded', () => {
    // 延迟一点确保所有样式都已加载
    setTimeout(() => {
        themeManager.applyTheme();
    }, 50);
});

// 导出到全局
window.themeManager = themeManager;