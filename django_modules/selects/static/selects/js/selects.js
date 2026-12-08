// django_modules/selects/static/selects/js/selects.js
/**
 * Инициализация Tom Select для [data-select].
 *
 * Поддержка:
 * - local: поиск по уже отрисованным <option>;
 * - remote: загрузка вариантов с JSON-endpoint;
 * - multiple: множественный выбор;
 * - cascade: зависимый select через data-select-parent.
 */
(function () {
    'use strict';

    const instances = new WeakMap();

    function parentValue(parent) {
        if (!parent) return '';
        return parent.tomselect ? parent.tomselect.getValue() : parent.value;
    }

    function remoteLoad(el) {
        return function (query, callback) {
            const url = new URL(el.dataset.selectUrl, window.location.origin);
            url.searchParams.set('q', query || '');
            url.searchParams.set('limit', el.dataset.selectPageSize || '20');

            const parent = el.dataset.selectParent ? document.querySelector(el.dataset.selectParent) : null;
            if (parent && el.dataset.selectParentParam) {
                const value = parentValue(parent);
                if (!value) {
                    callback([]);
                    return;
                }
                url.searchParams.set(el.dataset.selectParentParam, value);
            }

            fetch(url.toString(), {headers: {'X-Requested-With': 'XMLHttpRequest'}})
                .then((response) => (response.ok ? response.json() : {options: []}))
                .then((data) => callback(data.options || []))
                .catch(() => callback([]));
        };
    }

    function resetChild(el) {
        const child = el.tomselect;
        if (!child) return;

        const parent = el.dataset.selectParent ? document.querySelector(el.dataset.selectParent) : null;
        child.clear();
        child.clearOptions();

        if (!parent || !parentValue(parent)) {
            child.disable();
            return;
        }

        child.enable();
        if (typeof child.load === 'function') {
            child.load('');
        }
    }

    function bindCascade(el) {
        const selector = el.dataset.selectParent;
        if (!selector) return;

        const parent = document.querySelector(selector);
        if (!parent) return;

        if (parent.tomselect) {
            parent.tomselect.on('change', () => resetChild(el));
        } else {
            parent.addEventListener('change', () => resetChild(el));
        }

        if (!parentValue(parent)) {
            el.tomselect.disable();
        }
    }

    function getCookie(name) {
        const parts = document.cookie ? document.cookie.split(';') : [];
        for (const part of parts) {
            const trimmed = part.trim();
            if (trimmed.startsWith(`${name}=`)) {
                return decodeURIComponent(trimmed.slice(name.length + 1));
            }
        }
        return '';
    }

    function initSelect(el) {
        if (el.tomselect || !window.TomSelect) return;

        const remote = el.dataset.selectMode === 'remote';
        const multiple = el.multiple;
        const createUrl = el.dataset.selectCreateUrl;

        const config = {
            maxOptions: 100,
            loadThrottle: 300,
            placeholder: el.dataset.selectPlaceholder || '— выберите —',
            plugins: multiple ? ['remove_button'] : [],
        };

        if (multiple) {
            config.maxItems = null;
            config.hideSelected = true;
        }

        if (remote) {
            config.valueField = 'value';
            config.labelField = 'text';
            config.searchField = ['text'];
            config.preload = true;
            config.shouldLoad = () => true;
            config.load = remoteLoad(el);
        }

        if (createUrl) {
            config.persist = false;
            config.create = function (input, callback) {
                fetch(createUrl, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': getCookie('csrftoken'),
                        'X-Requested-With': 'XMLHttpRequest',
                    },
                    body: JSON.stringify({name: input}),
                })
                    .then((response) => (response.ok ? response.json() : {error: true}))
                    .then((data) => {
                        if (data.error || !data.value) {
                            callback();
                            return;
                        }
                        callback({value: String(data.value), text: data.text});
                    })
                    .catch(() => callback());
            };
            config.createOnBlur = true;
        }

        const instance = new TomSelect(el, config);
        instances.set(el, instance);
        el.tomselect = instance;

        bindCascade(el);
    }

    function initAll(root) {
        const scope = root || document;
        if (scope.matches && scope.matches('select[data-select]')) {
            initSelect(scope);
        }
        scope.querySelectorAll('select[data-select]').forEach(initSelect);
    }

    function destroyAll(root) {
        const scope = root || document;
        if (scope.matches && scope.matches('select[data-select]') && scope.tomselect) {
            scope.tomselect.destroy();
            delete scope.tomselect;
        }
        scope.querySelectorAll('select[data-select]').forEach((el) => {
            if (el.tomselect) {
                el.tomselect.destroy();
                delete el.tomselect;
            }
        });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => initAll());
    } else {
        initAll();
    }

    document.body.addEventListener('htmx:afterSettle', (event) => initAll(event.target));
    document.body.addEventListener('htmx:beforeCleanupElement', (event) => destroyAll(event.target));
})();
