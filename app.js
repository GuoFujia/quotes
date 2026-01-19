const { createApp, ref, computed, onMounted, nextTick } = Vue;

/**
 * API 请求工具函数。
 * 输入：url、method、data。
 * 输出：Promise<any>。
 * 作用：统一处理 API 请求。
 */
async function apiRequest(url, method = 'GET', data = null) {
    try {
        const options = {
            method: method,
            headers: {
                'Content-Type': 'application/json'
            },
            credentials: 'include'
        };

        if (data) {
            options.body = JSON.stringify(data);
        }

        const response = await fetch(url, options);
        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || '请求失败');
        }

        return result;
    } catch (error) {
        console.error('API 请求失败：', error);
        throw error;
    }
}

/**
 * 格式化时间显示。
 * 输入：timeString（ISO 时间字符串）。
 * 输出：格式化后的时间字符串。
 * 作用：将 ISO 时间转换为可读格式。
 */
function formatTime(timeString) {
    try {
        if (!timeString) {
            return '';
        }

        const date = new Date(timeString);
        const now = new Date();
        const diff = now - date;

        const seconds = Math.floor(diff / 1000);
        const minutes = Math.floor(seconds / 60);
        const hours = Math.floor(minutes / 60);
        const days = Math.floor(hours / 24);

        if (days > 0) {
            return `${days} 天前`;
        }

        if (hours > 0) {
            return `${hours} 小时前`;
        }

        if (minutes > 0) {
            return `${minutes} 分钟前`;
        }

        return '刚刚';
    } catch (error) {
        console.error('格式化时间失败：', error);
        return timeString;
    }
}

const App = {
    /**
     * 组件初始化入口。
     * 输入：无。
     * 输出：模板可用的状态与方法。
     * 作用：创建页面数据与交互逻辑。
     */
    setup() {
        try {
            // 状态定义
            const quotes = ref([]);
            const tags = ref([]);
            const keywords = ref([]);
            const authors = ref([]);
            const currentFilter = ref('全部');
            const currentUser = ref(null);
            const showToast = ref(false);
            const toastMessage = ref('');
            const randomQuotes = ref([]);
            const loading = ref(false);

            // 模态框状态
            const showLoginModal = ref(false);
            const showRegisterModal = ref(false);
            const showUploadTagModal = ref(false);
            const showUploadKeywordModal = ref(false);
            const showUploadQuoteModal = ref(false);
            const showCommentModal = ref(false);
            const showQuoteDetailModal = ref(false);
            const showCommentsModal = ref(false);
            const selectedQuote = ref(null);

            // 表单数据
            const loginForm = ref({ username: '', password: '' });
            const registerForm = ref({ username: '', password: '', inviteCode: '' });
            const tagForm = ref({ name: '', description: '' });
            const keywordForm = ref({ keyword: '', description: '' });
            const quoteForm = ref({
                content: '',
                author: '',
                authorType: 'select',
                tags: []
            });
            const commentForm = ref({ content: '', quoteId: null });

            /**
             * 计算全部标签列表。
             * 输入：无。
             * 输出：标签数组。
             * 作用：从语录和标签数据中提取所有唯一标签。
             */
            function computeAllTags() {
                try {
                    const tagSet = new Set(['全部']);

                    // 从语录中提取标签
                    for (const quote of quotes.value) {
                        if (quote.tags) {
                            for (const tag of quote.tags) {
                                tagSet.add(tag);
                            }
                        }
                    }

                    // 从标签数据中提取
                    for (const tag of tags.value) {
                        tagSet.add(tag.name);
                    }

                    return Array.from(tagSet);
                } catch (error) {
                    console.error('计算标签失败：', error);
                    return ['全部'];
                }
            }

            const allTags = computed(computeAllTags);

            /**
             * 计算可用的标签列表（用于上传语录时的选择）。
             * 输入：无。
             * 输出：标签对象数组。
             * 作用：返回所有已上传的标签。
             */
            const availableTags = computed(() => {
                try {
                    return tags.value || [];
                } catch (error) {
                    console.error('获取可用标签失败：', error);
                    return [];
                }
            });

            /**
             * 计算过滤后的语录列表。
             * 输入：无。
             * 输出：语录数组。
             * 作用：根据当前标签过滤语录。
             */
            function computeFilteredQuotes() {
                try {
                    if (currentFilter.value === '全部') {
                        return quotes.value;
                    }

                    const result = [];

                    for (const quote of quotes.value) {
                        if (quote.tags && quote.tags.includes(currentFilter.value)) {
                            result.push(quote);
                        }
                    }

                    return result;
                } catch (error) {
                    console.error('过滤语录失败：', error);
                    return [];
                }
            }

            const filteredQuotes = computed(computeFilteredQuotes);

            /**
             * 显示 Toast 提示。
             * 输入：msg（提示文本）。
             * 输出：无。
             * 作用：控制提示显示与隐藏。
             */
            function showNotification(msg) {
                try {
                    toastMessage.value = msg;
                    showToast.value = true;

                    function hideToast() {
                        try {
                            showToast.value = false;
                        } catch (error) {
                            console.error('关闭提示失败：', error);
                        }
                    }

                    setTimeout(hideToast, 3000);
                } catch (error) {
                    console.error('提示失败：', error);
                }
            }

            /**
             * 加载语录数据。
             * 输入：无。
             * 输出：Promise<void>。
             * 作用：从 API 加载语录列表。
             */
            async function loadQuotes() {
                try {
                    loading.value = true;
                    const data = await apiRequest('/api/quotes');
                    quotes.value = data;
                } catch (error) {
                    console.error('加载语录失败：', error);
                    showNotification('加载语录失败，请稍后再试。');
                } finally {
                    loading.value = false;
                }
            }

            /**
             * 加载标签数据。
             * 输入：无。
             * 输出：Promise<void>。
             * 作用：从 API 加载标签列表。
             */
            async function loadTags() {
                try {
                    const data = await apiRequest('/api/tags');
                    tags.value = data;
                } catch (error) {
                    console.error('加载标签失败：', error);
                }
            }

            /**
             * 加载作者数据。
             * 输入：无。
             * 输出：Promise<void>。
             * 作用：从 API 加载作者列表。
             */
            async function loadAuthors() {
                try {
                    const data = await apiRequest('/api/authors');
                    authors.value = data;
                } catch (error) {
                    console.error('加载作者失败：', error);
                }
            }

            /**
             * 加载关键字数据。
             * 输入：无。
             * 输出：Promise<void>。
             * 作用：从 API 加载关键字列表。
             */
            async function loadKeywords() {
                try {
                    const data = await apiRequest('/api/keywords');
                    keywords.value = data;
                } catch (error) {
                    console.error('加载关键字失败：', error);
                }
            }

            /**
             * 处理用户登录。
             * 输入：无。
             * 输出：Promise<void>。
             * 作用：提交登录表单并处理响应，保存登录状态到缓存。
             */
            async function handleLogin() {
                try {
                    const result = await apiRequest('/api/login', 'POST', {
                        username: loginForm.value.username,
                        password: loginForm.value.password
                    });

                    currentUser.value = result.username;
                    
                    // 保存登录状态到 localStorage
                    try {
                        localStorage.setItem('currentUser', result.username);
                    } catch (e) {
                        console.warn('保存登录状态失败：', e);
                    }
                    
                    showLoginModal.value = false;
                    loginForm.value = { username: '', password: '' };
                    showNotification('登录成功！');
                } catch (error) {
                    console.error('登录失败：', error);
                    showNotification(error.message || '登录失败，请检查用户名和密码。');
                }
            }

            /**
             * 处理用户注册。
             * 输入：无。
             * 输出：Promise<void>。
             * 作用：提交注册表单并处理响应，保存登录状态到缓存。
             */
            async function handleRegister() {
                try {
                    const result = await apiRequest('/api/register', 'POST', {
                        username: registerForm.value.username,
                        password: registerForm.value.password,
                        inviteCode: registerForm.value.inviteCode
                    });

                    currentUser.value = result.username;
                    
                    // 保存登录状态到 localStorage
                    try {
                        localStorage.setItem('currentUser', result.username);
                    } catch (e) {
                        console.warn('保存登录状态失败：', e);
                    }
                    
                    showRegisterModal.value = false;
                    registerForm.value = { username: '', password: '', inviteCode: '' };
                    showNotification('注册成功！');
                } catch (error) {
                    console.error('注册失败：', error);
                    showNotification(error.message || '注册失败，请检查信息。');
                }
            }

            /**
             * 处理用户登出。
             * 输入：无。
             * 输出：无。
             * 作用：清除登录状态和缓存。
             */
            function logout() {
                try {
                    currentUser.value = null;
                    
                    // 清除登录状态缓存
                    try {
                        localStorage.removeItem('currentUser');
                    } catch (e) {
                        console.warn('清除登录状态失败：', e);
                    }
                    
                    showNotification('已退出登录');
                } catch (error) {
                    console.error('登出失败：', error);
                }
            }

            /**
             * 处理上传标签。
             * 输入：无。
             * 输出：Promise<void>。
             * 作用：提交标签表单并刷新标签列表。
             */
            async function handleUploadTag() {
                try {
                    await apiRequest('/api/tags', 'POST', {
                        name: tagForm.value.name,
                        description: tagForm.value.description
                    });

                    await loadTags();
                    showUploadTagModal.value = false;
                    tagForm.value = { name: '', description: '' };
                    showNotification('标签上传成功！');
                } catch (error) {
                    console.error('上传标签失败：', error);
                    showNotification(error.message || '上传标签失败，请稍后再试。');
                }
            }

            /**
             * 处理上传关键字。
             * 输入：无。
             * 输出：Promise<void>。
             * 作用：提交关键字表单并刷新关键字列表。
             */
            async function handleUploadKeyword() {
                try {
                    await apiRequest('/api/keywords', 'POST', {
                        keyword: keywordForm.value.keyword,
                        description: keywordForm.value.description
                    });

                    await loadKeywords();
                    showUploadKeywordModal.value = false;
                    keywordForm.value = { keyword: '', description: '' };
                    showNotification('关键字上传成功！');
                } catch (error) {
                    console.error('上传关键字失败：', error);
                    showNotification(error.message || '上传关键字失败，请稍后再试。');
                }
            }

            /**
             * 打开语录详情弹窗。
             * 输入：quote（语录对象）。
             * 输出：无。
             * 作用：显示语录的详细信息。
             */
            function openQuoteDetailModal(quote) {
                try {
                    selectedQuote.value = quote;
                    showQuoteDetailModal.value = true;
                } catch (error) {
                    console.error('打开详情失败：', error);
                }
            }

            /**
             * 打开评论弹窗。
             * 输入：quote（语录对象）。
             * 输出：无。
             * 作用：显示所有评论。
             */
            function openCommentsModal(quote) {
                try {
                    selectedQuote.value = quote;
                    showCommentsModal.value = true;
                } catch (error) {
                    console.error('打开评论失败：', error);
                }
            }

            /**
             * 处理上传语录。
             * 输入：无。
             * 输出：Promise<void>。
             * 作用：提交语录表单并刷新语录列表。
             */
            async function handleUploadQuote() {
                try {
                    if (!quoteForm.value.author || quoteForm.value.tags.length === 0) {
                        showNotification('请填写作者并至少选择一个标签');
                        return;
                    }

                    await apiRequest('/api/quotes', 'POST', {
                        content: quoteForm.value.content,
                        author: quoteForm.value.author,
                        tags: quoteForm.value.tags
                    });

                    await loadQuotes();
                    showUploadQuoteModal.value = false;
                    quoteForm.value = {
                        content: '',
                        author: '',
                        authorType: 'select',
                        tags: []
                    };
                    showNotification('语录上传成功！');
                } catch (error) {
                    console.error('上传语录失败：', error);
                    showNotification(error.message || '上传语录失败，请稍后再试。');
                }
            }

            /**
             * 打开评论模态框。
             * 输入：quote（语录对象）。
             * 输出：无。
             * 作用：设置当前语录并显示评论表单。
             */
            function openCommentModal(quote) {
                try {
                    commentForm.value.quoteId = quote.id;
                    commentForm.value.content = '';
                    showCommentModal.value = true;
                } catch (error) {
                    console.error('打开评论失败：', error);
                }
            }

            /**
             * 处理添加评论。
             * 输入：无。
             * 输出：Promise<void>。
             * 作用：提交评论并刷新语录列表。
             */
            async function handleAddComment() {
                try {
                    await apiRequest('/api/comments', 'POST', {
                        quoteId: commentForm.value.quoteId,
                        content: commentForm.value.content
                    });

                    await loadQuotes();
                    showCommentModal.value = false;
                    commentForm.value = { content: '', quoteId: null };
                    showNotification('评论添加成功！');
                } catch (error) {
                    console.error('添加评论失败：', error);
                    showNotification(error.message || '添加评论失败，请稍后再试。');
                }
            }

            /**
             * 随机选择推荐语录。
             * 输入：无。
             * 输出：无。
             * 作用：随机展示 3 条语录。
             */
            function shuffleQuotes() {
                try {
                    if (quotes.value.length === 0) {
                        return;
                    }

                    const shuffled = [...quotes.value].sort(() => 0.5 - Math.random());
                    randomQuotes.value = shuffled.slice(0, 3);

                    nextTick(() => animateCards());
                } catch (error) {
                    console.error('随机推荐失败：', error);
                    showNotification('随机推荐失败，请稍后再试。');
                }
            }

            /**
             * 切换筛选标签。
             * 输入：tag（标签字符串）。
             * 输出：无。
             * 作用：更新筛选条件并触发动画。
             */
            function setFilter(tag) {
                try {
                    currentFilter.value = tag;
                    nextTick(() => animateCards());
                } catch (error) {
                    console.error('切换标签失败：', error);
                    showNotification('切换标签失败，请稍后再试。');
                }
            }

            /**
             * 处理语录内容，插入关键字提示。
             * 输入：text（原始文本）。
             * 输出：处理后的 HTML 字符串。
             * 作用：为关键字生成提示气泡，在文本中高亮关键字。
             */
            function processContent(text) {
                try {
                    if (!text) {
                        return '';
                    }

                    if (!keywords.value || keywords.value.length === 0) {
                        return text;
                    }

                    let processed = text;

                    // 遍历所有关键字，在文本中查找并替换
                    // 按关键字长度从长到短排序，避免短关键字覆盖长关键字（如"大香芋"应该先于"香芋"匹配）
                    const sortedKeywords = [...keywords.value].sort((a, b) => {
                        return (b.keyword || '').length - (a.keyword || '').length;
                    });

                    // 先标记HTML标签，避免替换标签内的内容
                    const htmlMarkers = [];
                    let markerIndex = 0;
                    
                    // 临时替换HTML标签为标记
                    processed = processed.replace(/<[^>]+>/g, (match) => {
                        const marker = `__HTML_MARKER_${markerIndex}__`;
                        htmlMarkers[markerIndex] = match;
                        markerIndex++;
                        return marker;
                    });
                    
                    // 在纯文本中替换所有关键字
                    for (const keywordObj of sortedKeywords) {
                        const keyword = keywordObj.keyword;
                        const description = keywordObj.description || '';

                        if (!keyword) {
                            continue;
                        }

                        // 转义特殊字符
                        const escapedKeyword = keyword.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
                        
                        // 在纯文本中替换关键字
                        processed = processed.replace(new RegExp(escapedKeyword, 'g'), (match) => {
                            return `<span class="tooltip-trigger">${match}<span class="tooltip-box">${description}</span></span>`;
                        });
                    }
                    
                    // 恢复HTML标签
                    for (let i = 0; i < htmlMarkers.length; i++) {
                        processed = processed.replace(`__HTML_MARKER_${i}__`, htmlMarkers[i]);
                    }

                    return processed;
                } catch (error) {
                    console.error('处理内容失败：', error);
                    return text || '';
                }
            }

            /**
             * 复制语录到剪贴板。
             * 输入：quote（语录对象）。
             * 输出：Promise<void>。
             * 作用：复制并提示用户。
             */
            async function shareQuote(quote) {
                try {
                    const text = `"${quote.content}" —— ${quote.author}`;

                    await navigator.clipboard.writeText(text);
                    showNotification('已复制到剪贴板，快去分享吧！');
                } catch (error) {
                    console.error('复制失败：', error);
                    showNotification('复制失败，请手动选择文本。');
                }
            }

            /**
             * 执行卡片动画。
             * 输入：无。
             * 输出：无。
             * 作用：卡片淡入上移动画。
             */
            function animateCards() {
                try {
                    gsap.killTweensOf('.quote-card');

                    gsap.fromTo(
                        '.quote-card',
                        { y: 30, opacity: 0 },
                        { y: 0, opacity: 1, duration: 0.6, stagger: 0.1, ease: 'power2.out' }
                    );
                } catch (error) {
                    console.error('动画失败：', error);
                }
            }

            /**
             * 页面挂载后的初始化。
             * 输入：无。
             * 输出：无。
             * 作用：加载数据并初始化页面。
             */
            /**
             * 检查登录状态。
             * 输入：无。
             * 输出：无。
             * 作用：从缓存中恢复登录状态。
             */
            function checkLoginStatus() {
                try {
                    const savedUser = localStorage.getItem('currentUser');
                    if (savedUser) {
                        currentUser.value = savedUser;
                    }
                } catch (error) {
                    console.error('检查登录状态失败：', error);
                    currentUser.value = null;
                }
            }

            async function handleMounted() {
                try {
                    // 先检查登录状态
                    checkLoginStatus();
                    
                    // 加载数据
                    await Promise.all([
                        loadQuotes(),
                        loadTags(),
                        loadKeywords(),
                        loadAuthors()
                    ]);

                    shuffleQuotes();
                    animateCards();
                } catch (error) {
                    console.error('初始化失败：', error);
                }
            }

            onMounted(handleMounted);

            return {
                quotes,
                tags,
                keywords,
                authors,
                currentFilter,
                currentUser,
                showToast,
                toastMessage,
                randomQuotes,
                loading,
                showLoginModal,
                showRegisterModal,
                showUploadTagModal,
                showUploadKeywordModal,
                showUploadQuoteModal,
                showCommentModal,
                showQuoteDetailModal,
                showCommentsModal,
                selectedQuote,
                loginForm,
                registerForm,
                tagForm,
                keywordForm,
                quoteForm,
                commentForm,
                allTags,
                availableTags,
                filteredQuotes,
                handleLogin,
                handleRegister,
                logout,
                handleUploadTag,
                handleUploadKeyword,
                handleUploadQuote,
                openCommentModal,
                openQuoteDetailModal,
                openCommentsModal,
                handleAddComment,
                shuffleQuotes,
                setFilter,
                processContent,
                shareQuote,
                formatTime,
                showNotification
            };
        } catch (error) {
            console.error('组件初始化失败：', error);
            return {};
        }
    }
};

createApp(App).mount('#app');
