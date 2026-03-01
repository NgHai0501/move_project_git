/**
 * UI Module - Renders all UI components.
 * Sprint 2: Thêm undo buttons, stats display, project count per group.
 */

const UI = {
    /**
     * Render source tree (groups + projects with checkboxes).
     */
    renderSourceTree(groups, container) {
        container.innerHTML = '';
        if (!groups || groups.length === 0) {
            container.innerHTML = '<p class="placeholder-text">Không tìm thấy groups nào</p>';
            return;
        }
        groups.forEach(group => {
            container.appendChild(this._createSourceGroupNode(group));
        });
    },

    _createSourceGroupNode(group) {
        const div = document.createElement('div');
        div.className = 'tree-group';
        div.dataset.groupId = group.id;

        const header = document.createElement('div');
        header.className = 'tree-group-header';
        header.innerHTML = `
            <span class="tree-toggle">▶</span>
            <span class="tree-group-icon">📁</span>
            <span class="tree-group-name">${this._escapeHtml(group.name)}</span>
            <span class="tree-group-count" id="group-count-${group.id}"></span>
            <button class="btn btn-sm btn-delete-inline" onclick="event.stopPropagation(); deleteSourceGroup(${group.id}, '${this._escapeHtml(group.name)}')" title="Xóa group">🗑️</button>
        `;

        const children = document.createElement('div');
        children.className = 'tree-group-children';

        // Add loading placeholder for projects
        const loadingDiv = document.createElement('div');
        loadingDiv.className = 'placeholder-text';
        loadingDiv.innerHTML = '<span class="spinner"></span> Bấm để tải projects...';
        loadingDiv.dataset.loading = 'true';
        children.appendChild(loadingDiv);

        // Render subgroups recursively
        if (group.subgroups && group.subgroups.length > 0) {
            group.subgroups.forEach(sub => {
                children.appendChild(this._createSourceGroupNode(sub));
            });
        }

        header.addEventListener('click', () => {
            const toggle = header.querySelector('.tree-toggle');
            toggle.classList.toggle('expanded');
            children.classList.toggle('expanded');

            // Load projects on first expand
            if (children.querySelector('[data-loading="true"]')) {
                loadSourceProjects(group.id, children);
            }
        });

        div.appendChild(header);
        div.appendChild(children);
        return div;
    },

    /**
     * Render projects inside a group (source side).
     */
    renderSourceProjects(projects, container, groupId) {
        // Remove loading placeholder
        const loading = container.querySelector('[data-loading="true"]');
        if (loading) loading.remove();

        // Update group count
        const countEl = document.getElementById(`group-count-${groupId}`);
        if (countEl) {
            countEl.textContent = `(${projects ? projects.length : 0})`;
        }

        if (!projects || projects.length === 0) {
            const empty = document.createElement('p');
            empty.className = 'placeholder-text';
            empty.textContent = 'Không có projects trong group này';
            const firstSubgroup = container.querySelector('.tree-group');
            if (firstSubgroup) {
                container.insertBefore(empty, firstSubgroup);
            } else {
                container.appendChild(empty);
            }
            return;
        }

        const fragment = document.createDocumentFragment();
        projects.forEach(project => {
            const div = document.createElement('div');
            div.className = 'tree-project';
            div.innerHTML = `
                <input type="checkbox" 
                    id="project-${project.id}" 
                    value="${project.id}"
                    data-project-name="${this._escapeHtml(project.name)}"
                    data-project-path="${this._escapeHtml(project.full_path)}"
                    data-project-url="${this._escapeHtml(project.http_url)}"
                    onchange="updateSelectedCount()">
                <span class="tree-project-icon">📄</span>
                <label for="project-${project.id}" class="tree-project-name">
                    ${this._escapeHtml(project.name)}
                </label>
                <button class="btn btn-sm btn-delete-inline" onclick="event.stopPropagation(); deleteSourceProject(${project.id}, '${this._escapeHtml(project.name)}')" title="Xóa project">🗑️</button>
            `;
            fragment.appendChild(div);
        });

        const firstSubgroup = container.querySelector('.tree-group');
        if (firstSubgroup) {
            container.insertBefore(fragment, firstSubgroup);
        } else {
            container.appendChild(fragment);
        }
    },

    /**
     * Render destination tree (groups with radio buttons).
     */
    renderDestTree(groups, container) {
        container.innerHTML = '';

        // Add root option
        const rootDiv = document.createElement('div');
        rootDiv.className = 'tree-group';
        rootDiv.innerHTML = `
            <div class="tree-group-header dest-selectable selected" onclick="selectDestGroup(null, '', 'Root (gốc)', this)">
                <input type="radio" name="dest-group" value="" checked>
                <span class="tree-group-icon">🏠</span>
                <span class="tree-group-name">Root (gốc)</span>
            </div>
        `;
        container.appendChild(rootDiv);

        if (!groups || groups.length === 0) {
            return;
        }

        groups.forEach(group => {
            container.appendChild(this._createDestGroupNode(group));
        });
    },

    _createDestGroupNode(group) {
        const div = document.createElement('div');
        div.className = 'tree-group';
        div.dataset.groupId = group.id;

        const hasSubgroups = group.subgroups && group.subgroups.length > 0;

        const header = document.createElement('div');
        header.className = 'tree-group-header dest-selectable';

        const radioValue = JSON.stringify({ id: group.id, path: group.full_path });
        header.innerHTML = `
            <input type="radio" name="dest-group" value='${radioValue}'>
            <span class="tree-toggle">▶</span>
            <span class="tree-group-icon">📁</span>
            <span class="tree-group-name">${this._escapeHtml(group.name)}</span>
            <span class="tree-group-count" id="dest-group-count-${group.id}"></span>
            <button class="btn btn-sm btn-delete-inline" onclick="event.stopPropagation(); deleteDestGroup(${group.id}, '${this._escapeHtml(group.name)}')" title="Xóa group">🗑️</button>
        `;

        // Children container (projects + subgroups)
        const children = document.createElement('div');
        children.className = 'tree-group-children';

        // Loading placeholder for projects
        const loadingDiv = document.createElement('div');
        loadingDiv.className = 'placeholder-text';
        loadingDiv.innerHTML = '<span class="spinner"></span> Bấm để xem projects...';
        loadingDiv.dataset.loading = 'true';
        children.appendChild(loadingDiv);

        // Render subgroups recursively
        if (hasSubgroups) {
            group.subgroups.forEach(sub => {
                children.appendChild(this._createDestGroupNode(sub));
            });
        }

        header.addEventListener('click', (e) => {
            if (e.target.tagName !== 'INPUT') {
                const radio = header.querySelector('input[type="radio"]');
                radio.checked = true;
            }
            document.querySelectorAll('.dest-selectable.selected').forEach(el => {
                el.classList.remove('selected');
            });
            header.classList.add('selected');
            selectDestGroup(group.id, group.full_path, group.name, header);

            // Toggle expand
            const toggle = header.querySelector('.tree-toggle');
            if (toggle) {
                toggle.classList.toggle('expanded');
                children.classList.toggle('expanded');
            }

            // Load projects on first expand
            if (children.querySelector('[data-loading="true"]')) {
                loadDestProjects(group.id, children);
            }
        });

        div.appendChild(header);
        div.appendChild(children);
        return div;
    },

    /**
     * Render projects inside a group (dest side — read-only, no checkboxes).
     */
    renderDestProjects(projects, container, groupId) {
        // Remove loading placeholder
        const loading = container.querySelector('[data-loading="true"]');
        if (loading) loading.remove();

        // Update group count
        const countEl = document.getElementById(`dest-group-count-${groupId}`);
        if (countEl) {
            countEl.textContent = `(${projects ? projects.length : 0})`;
        }

        if (!projects || projects.length === 0) {
            const empty = document.createElement('p');
            empty.className = 'placeholder-text';
            empty.textContent = 'Không có projects trong group này';
            const firstSubgroup = container.querySelector('.tree-group');
            if (firstSubgroup) {
                container.insertBefore(empty, firstSubgroup);
            } else {
                container.appendChild(empty);
            }
            return;
        }

        const fragment = document.createDocumentFragment();
        projects.forEach(project => {
            const div = document.createElement('div');
            div.className = 'tree-project dest-project-item';
            div.innerHTML = `
                <span class="tree-project-icon">📄</span>
                <span class="tree-project-name">${this._escapeHtml(project.name)}</span>
                <button class="btn btn-sm btn-delete-inline" onclick="event.stopPropagation(); deleteDestProject(${project.id}, '${this._escapeHtml(project.name)}')" title="Xóa project">🗑️</button>
            `;
            fragment.appendChild(div);
        });

        const firstSubgroup = container.querySelector('.tree-group');
        if (firstSubgroup) {
            container.insertBefore(fragment, firstSubgroup);
        } else {
            container.appendChild(fragment);
        }
    },

    /**
     * Populate the parent group select in Create Group dialog.
     */
    populateParentGroupSelect(groups, selectElement) {
        selectElement.innerHTML = '<option value="">-- Root (gốc) --</option>';
        this._addGroupOptions(groups, selectElement, 0);
    },

    _addGroupOptions(groups, selectElement, depth) {
        groups.forEach(group => {
            const option = document.createElement('option');
            option.value = group.id;
            option.textContent = '  '.repeat(depth) + group.name;
            selectElement.appendChild(option);

            if (group.subgroups && group.subgroups.length > 0) {
                this._addGroupOptions(group.subgroups, selectElement, depth + 1);
            }
        });
    },

    /**
     * Render project status list during migration.
     * Sprint 2: Thêm nút undo cho project DONE.
     */
    renderProjectStatusList(projects, container, showUndo = false) {
        container.innerHTML = '';
        projects.forEach(p => {
            const div = document.createElement('div');
            div.className = 'project-status-item';
            div.id = `status-${p.project_id}`;

            const statusLabels = {
                pending: '⏳ Chờ',
                cloning: '📥 Đang clone',
                pushing: '📤 Đang push',
                done: '✅ Xong',
                conflict: '⚠️ Xung đột',
                skipped: '⏭️ Bỏ qua',
                error: '❌ Lỗi'
            };

            let undoBtn = '';
            if (showUndo && p.status === 'done') {
                undoBtn = `<button class="btn btn-sm btn-undo" onclick="undoProject(${p.project_id})">↩️ Undo</button>`;
            }

            div.innerHTML = `
                <span class="name">${this._escapeHtml(p.project_name)}</span>
                <span class="status-right">
                    ${undoBtn}
                    <span class="badge ${p.status}">${statusLabels[p.status] || p.status}</span>
                </span>
            `;
            container.appendChild(div);
        });
    },

    /**
     * Update progress bar.
     */
    updateProgress(completed, total, currentProject) {
        const percent = total > 0 ? Math.round((completed / total) * 100) : 0;
        document.getElementById('progress-text').textContent = `${completed} / ${total}`;
        document.getElementById('progress-percent').textContent = `${percent}%`;
        document.getElementById('progress-fill').style.width = `${percent}%`;

        const currentDiv = document.getElementById('current-project');
        if (currentProject) {
            currentDiv.textContent = `Đang xử lý: ${currentProject}`;
        } else if (completed >= total && total > 0) {
            currentDiv.textContent = '✅ Hoàn thành!';
        } else {
            currentDiv.textContent = '';
        }
    },

    /**
     * Render log entries.
     */
    renderLogs(logs, container) {
        container.innerHTML = '';
        logs.forEach(log => {
            const div = document.createElement('div');
            div.className = 'log-entry';

            if (log.includes('TỔNG KẾT') || log.includes('Tổng kết')) {
                div.classList.add('success');  // Summary always green
            } else if (log.includes('❌') || log.includes('ERROR')) {
                div.classList.add('error');
            } else if (log.includes('✅')) {
                div.classList.add('success');
            } else if (log.includes('⚠️')) {
                div.classList.add('warning');
            }

            div.textContent = log;
            container.appendChild(div);
        });

        container.scrollTop = container.scrollHeight;
    },

    /**
     * Show conflict modal.
     */
    showConflictModal(projectId, projectName) {
        document.getElementById('conflict-message').textContent =
            `Project "${projectName}" đã tồn tại ở destination. Bạn muốn ghi đè hay bỏ qua?`;
        document.getElementById('conflict-modal').style.display = 'flex';
        document.getElementById('conflict-modal').dataset.projectId = projectId;
    },

    hideConflictModal() {
        document.getElementById('conflict-modal').style.display = 'none';
    },

    /**
     * Show summary after migration.
     */
    showSummary(summaryText) {
        const div = document.getElementById('migration-summary');
        div.textContent = summaryText;
        div.style.display = 'block';
    },

    /**
     * Set status badge.
     */
    setStatusBadge(elementId, type, message) {
        const badge = document.getElementById(elementId);
        badge.className = `status-badge ${type}`;
        badge.innerHTML = message;
        badge.style.display = 'block';
    },

    /**
     * Update scope hint based on selected platform type.
     */
    updateScopeHint(type, isSource) {
        const hints = {
            gitlab: {
                source: 'read_api, read_repository (hoặc api)',
                dest: 'api'
            },
            github: {
                source: 'repo, read:org (hoặc admin:org)',
                dest: 'repo, admin:org'
            }
        };
        const elementId = isSource ? 'source-scope-text' : 'dest-scope-text';
        const side = isSource ? 'source' : 'dest';
        document.getElementById(elementId).textContent = hints[type]?.[side] || '';
    },

    /**
     * Update stats display.
     */
    updateStats(elementId, stats) {
        const el = document.getElementById(elementId);
        if (el && stats) {
            el.textContent = `${stats.total_projects} projects | ${stats.total_groups} groups`;
            el.style.display = 'inline';
        }
    },

    /**
     * Utility: escape HTML.
     */
    _escapeHtml(text) {
        if (!text) return '';
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
};
