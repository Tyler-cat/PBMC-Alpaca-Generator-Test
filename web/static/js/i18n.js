// 国际化 (i18n) 支持系统
// 完整的中英文多语言支持

class I18nManager {
    constructor() {
        this.currentLanguage = 'zh'; // 默认中文
        this.translations = {};
        this.observers = [];
        this.init();
    }
    
    init() {
        // 检测浏览器语言偏好
        this.detectBrowserLanguage();
        
        // 从本地存储加载语言设置
        this.loadLanguageFromStorage();
        
        // 定义翻译字典
        this.loadTranslations();
        
        // 监听语言变化
        this.setupLanguageObserver();
    }
    
    detectBrowserLanguage() {
        const browserLang = navigator.language || navigator.userLanguage;
        if (browserLang.startsWith('en')) {
            this.currentLanguage = 'en';
        } else if (browserLang.startsWith('zh')) {
            this.currentLanguage = 'zh';
        }
    }
    
    loadLanguageFromStorage() {
        const savedLang = localStorage.getItem('pbmc-language');
        if (savedLang && ['zh', 'en'].includes(savedLang)) {
            this.currentLanguage = savedLang;
        }
    }
    
    loadTranslations() {
        this.translations = {
            zh: {
                // 导航和基础
                'app-title': 'PBMC医学论文训练数据生成器',
                'app-subtitle': '智能医学论文处理平台',
                'home': '首页',
                'upload': '上传文件',
                'tasks': '任务管理',
                'language': '语言',
                'theme': '主题',
                'light-mode': '浅色模式',
                'dark-mode': '深色模式',
                
                // 首页内容
                'hero-title': 'PBMC医学论文训练数据生成器',
                'hero-description': '专业的医学论文智能处理平台，支持多种文件格式，一键生成高质量训练问题和Alpaca格式数据',
                'start-upload': '开始上传',
                'learn-more': '了解更多',
                'core-features': '核心功能特性',
                'features-subtitle': '专为PBMC和免疫细胞研究设计的智能化处理工具',
                
                // 功能特性
                'feature-1-title': '多格式支持',
                'feature-1-desc': '支持 PDF、DOCX、TXT、RTF、Markdown 等多种文件格式，智能提取文本内容，无需手动转换',
                'feature-2-title': '在线预览',
                'feature-2-desc': '上传后即可在线预览文件内容，确认文本提取质量，支持大文件快速预览和内容验证',
                'feature-3-title': '智能生成',
                'feature-3-desc': '基于先进的AI模型，智能生成高质量的PBMC相关问题，支持中英文输出和自定义参数配置',
                'feature-4-title': '实时进度',
                'feature-4-desc': '实时显示处理进度，支持多任务并行处理，详细的状态反馈和错误提示',
                'feature-5-title': '数据导出',
                'feature-5-desc': '自动生成Alpaca格式训练数据，支持多种输出格式，一键下载处理结果和详细报告',
                'feature-6-title': '安全可靠',
                'feature-6-desc': '企业级安全保障，本地处理不上传敏感数据，完整的错误处理和恢复机制',
                
                // 功能特性详细列表
                'pdf-docs': 'PDF 文档',
                'word-docs': 'Word 文档',
                'text-files': '纯文本文件',
                'markdown-files': 'Markdown 文件',
                'realtime-preview': '实时内容预览',
                'quality-validation': '提取质量验证',
                'large-file-support': '大文件支持',
                'batch-preview': '多文件批量预览',
                'ai-generation': 'AI智能生成',
                'multilang-support': '多语言支持',
                'quality-assessment': '质量自动评估',
                'configurable-params': '参数可配置',
                'realtime-tracking': '实时进度跟踪',
                'multi-task-mgmt': '多任务管理',
                'detailed-feedback': '详细状态反馈',
                'error-diagnosis': '错误诊断',
                'alpaca-format': 'Alpaca格式输出',
                'multiple-formats': '多种文件格式',
                'batch-download': '批量下载',
                'detailed-reports': '详细处理报告',
                'local-processing': '本地处理',
                'data-security': '数据安全',
                'error-recovery': '错误恢复',
                'log-recording': '日志记录',
                
                // 使用流程
                'usage-flow': '使用流程',
                'flow-subtitle': '简单三步，快速生成高质量训练数据',
                'step-1-title': '上传文件',
                'step-1-desc': '支持拖拽上传，批量选择多个文件，自动识别格式并提供预览',
                'step-2-title': '配置参数',
                'step-2-desc': '选择输出语言，设置问题数量，配置生成参数，一键开始处理',
                'step-3-title': '下载结果',
                'step-3-desc': '实时跟踪处理进度，完成后下载Alpaca训练数据',
                'start-now': '立即开始',
                
                // 统计数据
                'stat-formats': '支持文件格式',
                'stat-papers': '处理论文数量',
                'stat-questions': '生成问题数量',
                'stat-success': '处理成功率',
                
                // 上传页面
                'upload-title': '上传论文文件',
                'upload-subtitle': '支持 PDF, DOCX, TXT, RTF, Markdown 等多种格式',
                'upload-drag-text': '拖拽文件到此处或点击上传',
                'upload-size-limit': '支持多文件同时上传，单文件最大 100MB',
                'select-files': '选择文件',
                'selected-files': '已选择的文件',
                'start-upload': '开始上传',
                'clear-list': '清空列表',
                
                // 处理配置
                'processing-config': '处理配置',
                'api-provider': 'API提供商',
                'api-provider-help': '选择AI服务提供商',
                'openrouter-recommended': 'OpenRouter (推荐)',
                'siliconflow-china': 'SiliconFlow (国内)',
                'google-gemini': 'Google Gemini',
                'questions-count': '问题数量',
                'questions-count-help': '每篇论文生成的问题数量',
                'questions-10': '10个问题',
                'questions-20': '20个问题',
                'questions-35': '35个问题',
                'questions-50': '50个问题',
                'question-language': '问题语言',
                'question-language-help': '生成问题使用的语言',
                'think-language': '思考语言',
                'think-language-help': 'AI思考过程使用的语言',
                'output-language': '输出语言',
                'output-language-help': '最终答案的语言',
                'concurrent-count': '并发数量',
                'concurrent-count-help': '同时处理的API请求数量',
                'concurrent-1': '1 (安全)',
                'concurrent-2': '2 (推荐)',
                'concurrent-5': '5 (平衡)',
                'concurrent-10': '10 (快速)',
                'chinese': '中文',
                'english': 'English',
                'bilingual': '双语',
                
                // API配置提示
                'api-config-note': '注意：',
                'api-config-detail': '系统将使用 <code>.env</code> 文件中配置的API密钥。请确保已正确配置所选API提供商的密钥。',
                'api-config-help': '如需修改API配置，请联系系统管理员或查看 <code>.env.example</code> 文件。',
                'preview-files': '预览文件',
                'start-processing': '开始处理',
                'processing-time-note': '处理时间取决于文件大小和数量',
                
                // 预览模态框
                'file-preview': '文件预览',
                'close': '关闭',
                'loading': '加载中...',
                'preview-failed': '预览失败',
                
                // 进度和状态
                'processing-progress': '处理进度',
                'preparing': '准备中...',
                'initializing': '正在初始化...',
                'format-conversion': '格式转换',
                'question-generation': '问题生成',
                'completing-process': '完成处理',
                'process-completed': '处理完成',
                'process-failed': '处理失败',
                'task-completed': '任务处理完成！',
                'task-failed': '任务处理失败',
                'unknown-error': '未知错误',
                
                // 通知消息
                'notification': '通知',
                'just-now': '刚刚',
                'upload-success': '文件上传成功！',
                'upload-failed': '上传失败',
                'uploading': '上传中...',
                'processing-failed': '处理失败',
                'unsupported-files': '部分文件格式不支持，已自动过滤',
                'select-files-first': '请先选择文件',
                'upload-files-first': '请先上传文件',
                'processing-started': '开始处理，请耐心等待...',
                'connection-error': '连接错误',
                'file-removed': '文件已移除',
                'files-cleared': '文件列表已清空',
                
                // 页脚
                'footer-description': '专业的医学论文问题生成与Alpaca训练数据转换工具',
                'footer-features': '支持多种文件格式 | 实时进度跟踪 | 批量处理',
                
                // 任务管理页面
                'tasks-description': '查看和管理所有处理任务',
                'new-task': '新建任务',
                'all': '全部',
                'processing': '处理中',
                'completed': '已完成',
                'failed': '失败',
                'task': '任务',
                'file-info': '文件信息',
                'process-status': '处理状态',
                'completed-percent': '完成',
                'process-completed': '处理完成',
                'process-failed': '处理失败',
                'alpaca-data': 'Alpaca数据',
                'process-report': '处理报告',
                'error-report': '错误报告',
                'details': '详情',
                'no-tasks': '暂无任务',
                'create-first-task': '创建第一个任务',
                'task-details': '任务详情',
                'more-files': '还有',
                'more-files-suffix': '个文件...',
                
                // 任务详情模态框
                'basic-info': '基本信息',
                'task-id': '任务ID',
                'status': '状态',
                'created-time': '创建时间',
                'progress': '进度',
                'file-list': '文件列表',
                'processing-results': '处理结果',
                'download-alpaca': '下载Alpaca数据',
                'download-report': '下载处理报告',
                'error-info': '错误信息',
                'load-failed': '加载失败',
                
                // 删除确认和操作消息
                'delete-confirm': '确定要删除这个任务吗？此操作无法撤销。',
                'task-deleted': '任务已删除',
                'delete-failed': '删除失败',
                'job-list-refreshed': '任务列表已刷新',
                'refresh-failed': '刷新任务列表失败',
                
                // 进度阶段文本
                'converting': '格式转换',
                'generating': '问题生成',
                'completing': '完成处理',
                'stage-completed': '处理完成',
                'stage-failed': '处理失败',
                
                // 通用
                'file': '文件',
                'characters': '字符',
                'preview': '预览',
                'full': '完整',
                'error': '错误',
                'success': '成功',
                'warning': '警告',
                'info': '信息',
                'cancel': '取消',
                'confirm': '确认',
                'save': '保存',
                'delete': '删除',
                'edit': '编辑',
                'view': '查看',
                'download': '下载'
            },
            
            en: {
                // Navigation and Basic
                'app-title': 'PBMC Medical Paper Training Data Generator',
                'app-subtitle': 'Intelligent Medical Paper Processing Platform',
                'home': 'Home',
                'upload': 'Upload Files',
                'tasks': 'Task Management',
                'language': 'Language',
                'theme': 'Theme',
                'light-mode': 'Light Mode',
                'dark-mode': 'Dark Mode',
                
                // Homepage Content
                'hero-title': 'PBMC Medical Paper Training Data Generator',
                'hero-description': 'Professional intelligent medical paper processing platform supporting multiple file formats, generating high-quality training questions and Alpaca format data with one click',
                'start-upload': 'Start Upload',
                'learn-more': 'Learn More',
                'core-features': 'Core Features',
                'features-subtitle': 'Intelligent processing tools designed specifically for PBMC and immune cell research',
                
                // Feature Details
                'feature-1-title': 'Multi-format Support',
                'feature-1-desc': 'Supports PDF, DOCX, TXT, RTF, Markdown and other file formats, intelligently extracts text content without manual conversion',
                'feature-2-title': 'Online Preview',
                'feature-2-desc': 'Preview file content online after upload, verify text extraction quality, support large file quick preview and content validation',
                'feature-3-title': 'Intelligent Generation',
                'feature-3-desc': 'Based on advanced AI models, intelligently generates high-quality PBMC-related questions, supports Chinese and English output and custom parameter configuration',
                'feature-4-title': 'Real-time Progress',
                'feature-4-desc': 'Real-time display of processing progress, supports multi-task parallel processing, detailed status feedback and error prompts',
                'feature-5-title': 'Data Export',
                'feature-5-desc': 'Automatically generates Alpaca format training data, supports multiple output formats, one-click download of processing results and detailed reports',
                'feature-6-title': 'Secure and Reliable',
                'feature-6-desc': 'Enterprise-level security assurance, local processing without uploading sensitive data, complete error handling and recovery mechanisms',
                
                // Feature Details List
                'pdf-docs': 'PDF Documents',
                'word-docs': 'Word Documents',
                'text-files': 'Plain Text Files',
                'markdown-files': 'Markdown Files',
                'realtime-preview': 'Real-time Content Preview',
                'quality-validation': 'Extraction Quality Validation',
                'large-file-support': 'Large File Support',
                'batch-preview': 'Multi-file Batch Preview',
                'ai-generation': 'AI Intelligent Generation',
                'multilang-support': 'Multi-language Support',
                'quality-assessment': 'Automatic Quality Assessment',
                'configurable-params': 'Configurable Parameters',
                'realtime-tracking': 'Real-time Progress Tracking',
                'multi-task-mgmt': 'Multi-task Management',
                'detailed-feedback': 'Detailed Status Feedback',
                'error-diagnosis': 'Error Diagnosis',
                'alpaca-format': 'Alpaca Format Output',
                'multiple-formats': 'Multiple File Formats',
                'batch-download': 'Batch Download',
                'detailed-reports': 'Detailed Processing Reports',
                'local-processing': 'Local Processing',
                'data-security': 'Data Security',
                'error-recovery': 'Error Recovery',
                'log-recording': 'Log Recording',
                
                // Usage Flow
                'usage-flow': 'Usage Flow',
                'flow-subtitle': 'Three simple steps to quickly generate high-quality training data',
                'step-1-title': 'Upload Files',
                'step-1-desc': 'Support drag and drop upload, batch select multiple files, automatically recognize formats and provide preview',
                'step-2-title': 'Configure Parameters',
                'step-2-desc': 'Select output language, set question count, configure generation parameters, start processing with one click',
                'step-3-title': 'Download Results',
                'step-3-desc': 'Real-time tracking of processing progress, download Alpaca training data after completion',
                'start-now': 'Start Now',
                
                // Statistics
                'stat-formats': 'Supported File Formats',
                'stat-papers': 'Processed Papers',
                'stat-questions': 'Generated Questions',
                'stat-success': 'Success Rate',
                
                // Upload Page
                'upload-title': 'Upload Paper Files',
                'upload-subtitle': 'Supports PDF, DOCX, TXT, RTF, Markdown and other formats',
                'upload-drag-text': 'Drag files here or click to upload',
                'upload-size-limit': 'Supports multiple file upload simultaneously, maximum 100MB per file',
                'select-files': 'Select Files',
                'selected-files': 'Selected Files',
                'start-upload': 'Start Upload',
                'clear-list': 'Clear List',
                
                // Processing Configuration
                'processing-config': 'Processing Configuration',
                'api-provider': 'API Provider',
                'api-provider-help': 'Select AI service provider',
                'openrouter-recommended': 'OpenRouter (Recommended)',
                'siliconflow-china': 'SiliconFlow (China)',
                'google-gemini': 'Google Gemini',
                'questions-count': 'Question Count',
                'questions-count-help': 'Number of questions generated per paper',
                'questions-10': '10 Questions',
                'questions-20': '20 Questions',
                'questions-35': '35 Questions',
                'questions-50': '50 Questions',
                'question-language': 'Question Language',
                'question-language-help': 'Language used for generating questions',
                'think-language': 'Think Language',
                'think-language-help': 'Language used in AI thinking process',
                'output-language': 'Output Language',
                'output-language-help': 'Language of final answers',
                'concurrent-count': 'Concurrent Count',
                'concurrent-count-help': 'Number of simultaneous API requests',
                'concurrent-1': '1 (Safe)',
                'concurrent-2': '2 (Recommended)',
                'concurrent-5': '5 (Balanced)',
                'concurrent-10': '10 (Fast)',
                'chinese': '中文',
                'english': 'English',
                'bilingual': 'Bilingual',
                
                // API Configuration Notice
                'api-config-note': 'Note:',
                'api-config-detail': 'The system will use API keys configured in the <code>.env</code> file. Please ensure the API key for the selected provider is correctly configured.',
                'api-config-help': 'To modify API configuration, please contact the system administrator or check the <code>.env.example</code> file.',
                'preview-files': 'Preview Files',
                'start-processing': 'Start Processing',
                'processing-time-note': 'Processing time depends on file size and quantity',
                
                // Preview Modal
                'file-preview': 'File Preview',
                'close': 'Close',
                'loading': 'Loading...',
                'preview-failed': 'Preview Failed',
                
                // Progress and Status
                'processing-progress': 'Processing Progress',
                'preparing': 'Preparing...',
                'initializing': 'Initializing...',
                'format-conversion': 'Format Conversion',
                'question-generation': 'Question Generation',
                'completing-process': 'Completing Process',
                'process-completed': 'Process Completed',
                'process-failed': 'Process Failed',
                'task-completed': 'Task processing completed!',
                'task-failed': 'Task processing failed',
                'unknown-error': 'Unknown error',
                
                // Notification Messages
                'notification': 'Notification',
                'just-now': 'Just now',
                'upload-success': 'File upload successful!',
                'upload-failed': 'Upload failed',
                'uploading': 'Uploading...',
                'processing-failed': 'Processing failed',
                'unsupported-files': 'Some file formats are not supported and have been automatically filtered',
                'select-files-first': 'Please select files first',
                'upload-files-first': 'Please upload files first',
                'processing-started': 'Processing started, please wait patiently...',
                'connection-error': 'Connection error',
                'file-removed': 'File removed',
                'files-cleared': 'File list cleared',
                
                // Footer
                'footer-description': 'Professional medical paper question generation and Alpaca training data conversion tool',
                'footer-features': 'Multiple file format support | Real-time progress tracking | Batch processing',
                
                // Task Management Page
                'tasks-description': 'View and manage all processing tasks',
                'new-task': 'New Task',
                'all': 'All',
                'processing': 'Processing',
                'completed': 'Completed',
                'failed': 'Failed',
                'task': 'Task',
                'file-info': 'File Information',
                'process-status': 'Process Status',
                'completed-percent': 'Completed',
                'process-completed': 'Process Completed',
                'process-failed': 'Process Failed',
                'alpaca-data': 'Alpaca Data',
                'process-report': 'Process Report',
                'error-report': 'Error Report',
                'details': 'Details',
                'no-tasks': 'No Tasks',
                'create-first-task': 'Create First Task',
                'task-details': 'Task Details',
                'more-files': 'And',
                'more-files-suffix': 'more files...',
                
                // Task Details Modal
                'basic-info': 'Basic Information',
                'task-id': 'Task ID',
                'status': 'Status',
                'created-time': 'Created Time',
                'progress': 'Progress',
                'file-list': 'File List',
                'processing-results': 'Processing Results',
                'download-alpaca': 'Download Alpaca Data',
                'download-report': 'Download Process Report',
                'error-info': 'Error Information',
                'load-failed': 'Load Failed',
                
                // Delete Confirmation and Operation Messages
                'delete-confirm': 'Are you sure you want to delete this task? This action cannot be undone.',
                'task-deleted': 'Task deleted',
                'delete-failed': 'Delete failed',
                'job-list-refreshed': 'Job list refreshed',
                'refresh-failed': 'Failed to refresh job list',
                
                // Progress Stage Text
                'converting': 'Format Conversion',
                'generating': 'Question Generation',
                'completing': 'Completing Process',
                'stage-completed': 'Process Completed',
                'stage-failed': 'Process Failed',
                
                // Common
                'file': 'File',
                'characters': 'Characters',
                'preview': 'Preview',
                'full': 'Full',
                'error': 'Error',
                'success': 'Success',
                'warning': 'Warning',
                'info': 'Info',
                'cancel': 'Cancel',
                'confirm': 'Confirm',
                'save': 'Save',
                'delete': 'Delete',
                'edit': 'Edit',
                'view': 'View',
                'download': 'Download'
            }
        };
    }
    
    setupLanguageObserver() {
        // 监听storage事件，同步多个标签页的语言设置
        window.addEventListener('storage', (e) => {
            if (e.key === 'pbmc-language' && e.newValue !== this.currentLanguage) {
                this.setLanguage(e.newValue);
            }
        });
    }
    
    // 获取当前语言
    getCurrentLanguage() {
        return this.currentLanguage;
    }
    
    // 设置语言
    setLanguage(language) {
        if (!['zh', 'en'].includes(language)) {
            console.warn(`Unsupported language: ${language}`);
            return;
        }
        
        const oldLanguage = this.currentLanguage;
        this.currentLanguage = language;
        
        // 保存到本地存储
        localStorage.setItem('pbmc-language', language);
        
        // 更新HTML lang属性
        document.documentElement.lang = language === 'zh' ? 'zh-CN' : 'en';
        
        // 通知观察者
        this.notifyObservers(language, oldLanguage);
        
        // 立即更新页面
        this.updatePage();
    }
    
    // 获取翻译文本
    t(key, fallback = null) {
        const text = this.translations[this.currentLanguage]?.[key];
        if (text) {
            return text;
        }
        
        // 尝试获取另一种语言的翻译作为备选
        const fallbackLang = this.currentLanguage === 'zh' ? 'en' : 'zh';
        const fallbackText = this.translations[fallbackLang]?.[key];
        
        if (fallbackText) {
            console.warn(`Missing translation for key "${key}" in language "${this.currentLanguage}", using fallback`);
            return fallbackText;
        }
        
        if (fallback) {
            return fallback;
        }
        
        console.warn(`Missing translation for key "${key}"`);
        return key; // 返回key本身作为最后的备选
    }
    
    // 添加观察者
    addObserver(callback) {
        this.observers.push(callback);
    }
    
    // 移除观察者
    removeObserver(callback) {
        const index = this.observers.indexOf(callback);
        if (index > -1) {
            this.observers.splice(index, 1);
        }
    }
    
    // 通知观察者
    notifyObservers(newLanguage, oldLanguage) {
        this.observers.forEach(callback => {
            try {
                callback(newLanguage, oldLanguage);
            } catch (error) {
                console.error('Error in language change observer:', error);
            }
        });
    }
    
    // 更新页面中的所有翻译文本
    updatePage() {
        // 更新所有带有 data-i18n 属性的元素
        document.querySelectorAll('[data-i18n]').forEach(element => {
            const key = element.getAttribute('data-i18n');
            const translation = this.t(key);
            
            // 根据元素类型决定更新方式
            if (element.tagName === 'INPUT' && element.type === 'text') {
                element.placeholder = translation;
            } else if (element.tagName === 'INPUT' && (element.type === 'button' || element.type === 'submit')) {
                element.value = translation;
            } else if (element.hasAttribute('title')) {
                element.title = translation;
            } else {
                element.textContent = translation;
            }
        });
        
        // 更新所有带有 data-i18n-html 属性的元素（允许HTML内容）
        document.querySelectorAll('[data-i18n-html]').forEach(element => {
            const key = element.getAttribute('data-i18n-html');
            const translation = this.t(key);
            element.innerHTML = translation;
        });
        
        // 更新所有带有 data-i18n-placeholder 属性的元素
        document.querySelectorAll('[data-i18n-placeholder]').forEach(element => {
            const key = element.getAttribute('data-i18n-placeholder');
            const translation = this.t(key);
            element.placeholder = translation;
        });
        
        // 更新所有带有 data-i18n-title 属性的元素
        document.querySelectorAll('[data-i18n-title]').forEach(element => {
            const key = element.getAttribute('data-i18n-title');
            const translation = this.t(key);
            element.title = translation;
        });
        
        // 触发自定义事件，让其他组件知道语言已更新
        document.dispatchEvent(new CustomEvent('languageChanged', {
            detail: { language: this.currentLanguage }
        }));
    }
    
    // 获取所有可用语言
    getAvailableLanguages() {
        return [
            { code: 'zh', name: '中文', nativeName: '中文' },
            { code: 'en', name: 'English', nativeName: 'English' }
        ];
    }
    
    // 格式化数字（考虑语言差异）
    formatNumber(number) {
        if (this.currentLanguage === 'zh') {
            return number.toLocaleString('zh-CN');
        } else {
            return number.toLocaleString('en-US');
        }
    }
    
    // 格式化日期（考虑语言差异）
    formatDate(date) {
        const options = {
            year: 'numeric',
            month: '2-digit',
            day: '2-digit',
            hour: '2-digit',
            minute: '2-digit'
        };
        
        if (this.currentLanguage === 'zh') {
            return date.toLocaleString('zh-CN', options);
        } else {
            return date.toLocaleString('en-US', options);
        }
    }
}

// 创建全局实例
const i18n = new I18nManager();

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', () => {
    i18n.updatePage();
});

// 导出到全局
window.i18n = i18n;