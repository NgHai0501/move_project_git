/**
 * App Module - Main application logic.
 * Sprint 2: sessionStorage, undo, stats, load all projects.
 */

// ==============================================================================
// State
// ==============================================================================
let selectedDestGroupId = null;
let selectedDestGroupPath = '';
let selectedDestGroupName = 'Root (gốc)';
let destGroups = [];
let pollingInterval = null;
let migrationDone = false;
let conflictShownFor = new Set();  // Track which project IDs already showed conflict modal

// ==============================================================================
// Init
// ==============================================================================
document.addEventListener('DOMContentLoaded', () => {
    // Update scope hints when platform type changes
    document.getElementById('source-type').addEventListener('change', (e) => {
        UI.updateScopeHint(e.target.value, true);
        saveToSession('source-type', e.target.value);
    });
    document.getElementById('dest-type').addEventListener('change', (e) => {
        UI.updateScopeHint(e.target.value, false);
        saveToSession('dest-type', e.target.value);
    });

    // Save URL to sessionStorage on change
    document.getElementById('source-url').addEventListener('change', (e) => {
        saveToSession('source-url', e.target.value);
    });
    document.getElementById('dest-url').addEventListener('change', (e) => {
        saveToSession('dest-url', e.target.value);
    });

    // Load from sessionStorage
    loadFromSession();

    // Initialize hints
    UI.updateScopeHint(document.getElementById('source-type').value, true);
    UI.updateScopeHint(document.getElementById('dest-type').value, false);
});

// ==============================================================================
// Session Storage (URL + type only, NOT token)
// ==============================================================================
function saveToSession(key, value) {
    try {
        sessionStorage.setItem(`git_migration_${key}`, value);
    } catch (e) { /* ignore */ }
}

function loadFromSession() {
    try {
        const fields = ['source-type', 'source-url', 'dest-type', 'dest-url'];
        fields.forEach(field => {
            const val = sessionStorage.getItem(`git_migration_${field}`);
            if (val) {
                document.getElementById(field).value = val;
            }
        });
    } catch (e) { /* ignore */ }
}

// ==============================================================================
// Source Connection
// ==============================================================================
function getSourceConfig() {
    return {
        type: document.getElementById('source-type').value,
        url: document.getElementById('source-url').value.trim(),
        token: document.getElementById('source-token').value.trim()
    };
}

function getDestConfig() {
    return {
        type: document.getElementById('dest-type').value,
        url: document.getElementById('dest-url').value.trim(),
        token: document.getElementById('dest-token').value.trim()
    };
}

async function checkSourceConnection() {
    const config = getSourceConfig();
    if (!config.url || !config.token) {
        UI.setStatusBadge('source-status', 'error', '⚠️ Vui lòng nhập URL và Token');
        return;
    }

    UI.setStatusBadge('source-status', 'loading', '<span class="spinner"></span> Đang kiểm tra...');

    try {
        const result = await API.checkSourceConnection(config.type, config.url, config.token);
        if (result.valid) {
            UI.setStatusBadge('source-status', 'success', `✅ ${result.message}`);
            // Load stats after successful check
            loadSourceStats();
        } else {
            let msg = `❌ ${result.message}`;
            if (result.missing_permissions && result.missing_permissions.length > 0) {
                msg += `<br>Thiếu scope: <strong>${result.missing_permissions.join(', ')}</strong>`;
            }
            UI.setStatusBadge('source-status', 'error', msg);
        }
    } catch (error) {
        UI.setStatusBadge('source-status', 'error', `❌ ${error.message}`);
    }
}

async function checkDestConnection() {
    const config = getDestConfig();
    if (!config.url || !config.token) {
        UI.setStatusBadge('dest-status', 'error', '⚠️ Vui lòng nhập URL và Token');
        return;
    }

    UI.setStatusBadge('dest-status', 'loading', '<span class="spinner"></span> Đang kiểm tra...');

    try {
        const result = await API.checkDestConnection(config.type, config.url, config.token);
        if (result.valid) {
            UI.setStatusBadge('dest-status', 'success', `✅ ${result.message}`);
            // Load stats after successful check
            loadDestStats();
        } else {
            let msg = `❌ ${result.message}`;
            if (result.missing_permissions && result.missing_permissions.length > 0) {
                msg += `<br>Thiếu scope: <strong>${result.missing_permissions.join(', ')}</strong>`;
            }
            UI.setStatusBadge('dest-status', 'error', msg);
        }
    } catch (error) {
        UI.setStatusBadge('dest-status', 'error', `❌ ${error.message}`);
    }
}

// ==============================================================================
// Stats
// ==============================================================================
async function loadSourceStats() {
    const config = getSourceConfig();
    if (!config.url || !config.token) return;
    try {
        const stats = await API.getSourceStats(config.type, config.url, config.token);
        UI.updateStats('source-stats', stats);
    } catch (e) { /* ignore */ }
}

async function loadDestStats() {
    const config = getDestConfig();
    if (!config.url || !config.token) return;
    try {
        const stats = await API.getDestStats(config.type, config.url, config.token);
        UI.updateStats('dest-stats', stats);
    } catch (e) { /* ignore */ }
}

// ==============================================================================
// Load Source Groups & Projects
// ==============================================================================
async function loadSourceGroups() {
    const config = getSourceConfig();
    if (!config.url || !config.token) {
        alert('Vui lòng nhập URL và Token cho Source');
        return;
    }

    const container = document.getElementById('source-tree');
    container.innerHTML = '<p class="placeholder-text"><span class="spinner"></span> Đang tải danh sách groups...</p>';

    try {
        const groups = await API.getSourceGroups(config.type, config.url, config.token);
        UI.renderSourceTree(groups, container);

        // Sprint 7: Load root/personal projects
        try {
            const rootProjects = await API.getSourceRootProjects(config.type, config.url, config.token);
            console.log('Source root projects loaded:', rootProjects ? rootProjects.length : 0);
            if (rootProjects && rootProjects.length > 0) {
                const rootSection = document.createElement('div');
                rootSection.className = 'tree-group root-projects-section';

                const header = document.createElement('div');
                header.className = 'tree-group-header';
                header.style.cssText = 'background:#f0f9ff; border-left: 3px solid #2563eb;';
                header.innerHTML = `
                    <span class="tree-group-icon">👤</span>
                    <span class="tree-group-name">Personal / Root</span>
                    <span class="tree-group-count">(${rootProjects.length})</span>
                `;
                rootSection.appendChild(header);

                const projectsContainer = document.createElement('div');
                projectsContainer.className = 'tree-group-children expanded';
                rootSection.appendChild(projectsContainer);

                // Render each project with checkbox
                rootProjects.forEach(project => {
                    const div = document.createElement('div');
                    div.className = 'tree-project';
                    div.innerHTML = `
                        <input type="checkbox" class="source-project-cb" 
                               data-project-id="${project.id}" 
                               data-project-name="${project.name}"
                               onchange="updateSelectedCount()">
                        <span class="tree-project-icon">📄</span>
                        <span class="tree-project-name">${project.name}</span>
                        <button class="btn btn-sm btn-delete-inline" onclick="event.stopPropagation(); deleteSourceProject(${project.id}, '${project.name}')" title="Xóa project">🗑️</button>
                    `;
                    projectsContainer.appendChild(div);
                });

                container.insertBefore(rootSection, container.firstChild);
            }
        } catch (rootErr) {
            console.error('Source root projects error:', rootErr);
        }

        document.getElementById('source-select-actions').style.display = 'flex';
    } catch (error) {
        container.innerHTML = `<p class="placeholder-text" style="color:#dc2626">❌ ${error.message}</p>`;
    }
}

async function loadSourceProjects(groupId, container) {
    const config = getSourceConfig();

    const loading = container.querySelector('[data-loading="true"]');
    if (loading) {
        loading.innerHTML = '<span class="spinner"></span> Đang tải projects...';
    }

    try {
        const projects = await API.getSourceProjects(groupId, config.type, config.url, config.token);
        UI.renderSourceProjects(projects, container, groupId);
        updateSelectedCount();
    } catch (error) {
        if (loading) {
            loading.innerHTML = `❌ ${error.message}`;
            loading.dataset.loading = 'false';
        }
    }
}

async function loadAllSourceProjects() {
    const config = getSourceConfig();
    if (!config.url || !config.token) {
        alert('Vui lòng nhập URL và Token cho Source');
        return;
    }

    // First load groups if not already loaded
    const container = document.getElementById('source-tree');
    const groups = container.querySelectorAll('.tree-group');
    if (groups.length === 0) {
        await loadSourceGroups();
    }

    // Expand all groups and load their projects
    const allGroups = container.querySelectorAll('.tree-group');
    for (const groupDiv of allGroups) {
        const groupId = groupDiv.dataset.groupId;
        if (!groupId) continue;

        const toggle = groupDiv.querySelector(':scope > .tree-group-header .tree-toggle');
        const children = groupDiv.querySelector(':scope > .tree-group-children');

        if (toggle && !toggle.classList.contains('expanded')) {
            toggle.classList.add('expanded');
            children.classList.add('expanded');
        }

        // Load projects if not loaded yet
        if (children && children.querySelector('[data-loading="true"]')) {
            await loadSourceProjects(parseInt(groupId), children);
        }
    }
}

// ==============================================================================
// Load Destination Groups
// ==============================================================================
async function loadDestGroups() {
    const config = getDestConfig();
    if (!config.url || !config.token) {
        alert('Vui lòng nhập URL và Token cho Destination');
        return;
    }

    const container = document.getElementById('dest-tree');
    container.innerHTML = '<p class="placeholder-text"><span class="spinner"></span> Đang tải danh sách groups...</p>';

    try {
        destGroups = await API.getDestGroups(config.type, config.url, config.token);
        UI.renderDestTree(destGroups, container);

        // Sprint 7: Load root/personal projects for dest
        try {
            const rootProjects = await API.getDestRootProjects(config.type, config.url, config.token);
            console.log('Dest root projects loaded:', rootProjects ? rootProjects.length : 0);
            if (rootProjects && rootProjects.length > 0) {
                const rootSection = document.createElement('div');
                rootSection.className = 'tree-group root-projects-section';

                const header = document.createElement('div');
                header.className = 'tree-group-header';
                header.style.cssText = 'background:#f0f9ff; border-left: 3px solid #2563eb;';
                header.innerHTML = `
                    <span class="tree-group-icon">👤</span>
                    <span class="tree-group-name">Personal / Root</span>
                    <span class="tree-group-count">(${rootProjects.length})</span>
                `;
                rootSection.appendChild(header);

                const projectsContainer = document.createElement('div');
                projectsContainer.className = 'tree-group-children expanded';
                rootSection.appendChild(projectsContainer);

                // Render each project manually (avoid renderDestProjects count issue)
                rootProjects.forEach(project => {
                    const div = document.createElement('div');
                    div.className = 'tree-project dest-project-item';
                    div.innerHTML = `
                        <span class="tree-project-icon">📄</span>
                        <span class="tree-project-name">${project.name}</span>
                        <button class="btn btn-sm btn-delete-inline" onclick="event.stopPropagation(); deleteDestProject(${project.id}, '${project.name}')" title="Xóa project">🗑️</button>
                    `;
                    projectsContainer.appendChild(div);
                });

                container.insertBefore(rootSection, container.firstChild);
            }
        } catch (rootErr) {
            console.error('Dest root projects error:', rootErr);
        }

        document.getElementById('dest-actions').style.display = 'flex';
        UI.populateParentGroupSelect(destGroups, document.getElementById('new-group-parent'));
    } catch (error) {
        container.innerHTML = `<p class="placeholder-text" style="color:#dc2626">❌ ${error.message}</p>`;
    }
}

async function loadDestProjects(groupId, container) {
    const config = getDestConfig();

    const loading = container.querySelector('[data-loading="true"]');
    if (loading) {
        loading.innerHTML = '<span class="spinner"></span> Đang tải projects...';
    }

    try {
        const projects = await API.getDestProjects(groupId, config.type, config.url, config.token);
        UI.renderDestProjects(projects, container, groupId);
    } catch (error) {
        if (loading) {
            loading.innerHTML = `❌ ${error.message}`;
            loading.dataset.loading = 'false';
        }
    }
}

// ==============================================================================
// Select/Deselect Projects
// ==============================================================================
function getSelectedProjects() {
    const checkboxes = document.querySelectorAll('#source-tree input[type="checkbox"]:checked');
    return Array.from(checkboxes).map(cb => ({
        id: parseInt(cb.value),
        name: cb.dataset.projectName,
        path: cb.dataset.projectPath,
        url: cb.dataset.projectUrl
    }));
}

function selectAllProjects() {
    document.querySelectorAll('#source-tree input[type="checkbox"]').forEach(cb => {
        cb.checked = true;
    });
    updateSelectedCount();
}

function deselectAllProjects() {
    document.querySelectorAll('#source-tree input[type="checkbox"]').forEach(cb => {
        cb.checked = false;
    });
    updateSelectedCount();
}

function updateSelectedCount() {
    const count = getSelectedProjects().length;
    document.getElementById('selected-count').textContent = `${count} project được chọn`;
    document.getElementById('btn-migrate').disabled = count === 0;
    // Sprint 5: show/hide bulk delete button
    const deleteBtn = document.getElementById('btn-delete-selected');
    if (deleteBtn) {
        deleteBtn.style.display = count > 0 ? 'inline-block' : 'none';
    }
}

// ==============================================================================
// Select Destination Group
// ==============================================================================
function selectDestGroup(groupId, groupPath, groupName, element) {
    selectedDestGroupId = groupId;
    selectedDestGroupPath = groupPath;
    selectedDestGroupName = groupName;
    document.getElementById('dest-target-text').textContent = groupName || 'Root (gốc)';
}

// ==============================================================================
// Create Group Dialog
// ==============================================================================
function showCreateGroupDialog() {
    document.getElementById('create-group-modal').style.display = 'flex';
    document.getElementById('new-group-name').value = '';
    document.getElementById('new-group-name').focus();
}

function hideCreateGroupDialog() {
    document.getElementById('create-group-modal').style.display = 'none';
}

async function createNewGroup() {
    const name = document.getElementById('new-group-name').value.trim();
    if (!name) {
        alert('Vui lòng nhập tên group');
        return;
    }

    const parentId = document.getElementById('new-group-parent').value || null;
    const config = getDestConfig();

    try {
        await API.createDestGroup(name, parentId ? parseInt(parentId) : null, '', config.type, config.url, config.token);
        hideCreateGroupDialog();
        await loadDestGroups();
        alert(`✅ Đã tạo group "${name}" thành công!`);
    } catch (error) {
        alert(`❌ Lỗi tạo group: ${error.message}`);
    }
}

// ==============================================================================
// Migration
// ==============================================================================
async function startMigration() {
    const selectedProjects = getSelectedProjects();
    if (selectedProjects.length === 0) {
        alert('Vui lòng chọn ít nhất 1 project');
        return;
    }

    const sourceConfig = getSourceConfig();
    const destConfig = getDestConfig();

    if (!sourceConfig.url || !sourceConfig.token) {
        alert('Vui lòng cấu hình Source');
        return;
    }
    if (!destConfig.url || !destConfig.token) {
        alert('Vui lòng cấu hình Destination');
        return;
    }

    const confirmMsg = `Bạn có chắc muốn chuyển ${selectedProjects.length} projects?\n\n` +
        `Source: ${sourceConfig.type} - ${sourceConfig.url}\n` +
        `Destination: ${destConfig.type} - ${destConfig.url}\n` +
        `Đích: ${selectedDestGroupName}`;

    if (!confirm(confirmMsg)) return;

    // Show progress section
    document.getElementById('progress-section').style.display = 'block';
    document.getElementById('migration-summary').style.display = 'none';
    document.getElementById('undo-actions').style.display = 'none';
    document.getElementById('btn-migrate').disabled = true;
    migrationDone = false;
    conflictShownFor.clear();  // Reset conflict tracking for new migration

    try {
        const request = {
            project_ids: selectedProjects.map(p => p.id),
            source_type: sourceConfig.type,
            source_url: sourceConfig.url,
            source_token: sourceConfig.token,
            dest_type: destConfig.type,
            dest_url: destConfig.url,
            dest_token: destConfig.token,
            dest_group_id: selectedDestGroupId,
            dest_group_path: selectedDestGroupPath
        };

        await API.startMigration(request);
        startPolling();

    } catch (error) {
        alert(`❌ Lỗi: ${error.message}`);
        document.getElementById('btn-migrate').disabled = false;
    }
}

// ==============================================================================
// Polling Migration Status
// ==============================================================================
function startPolling() {
    if (pollingInterval) clearInterval(pollingInterval);
    pollingInterval = setInterval(pollMigrationStatus, 2000);
    pollMigrationStatus();
}

function stopPolling() {
    if (pollingInterval) {
        clearInterval(pollingInterval);
        pollingInterval = null;
    }
}

async function pollMigrationStatus() {
    try {
        const status = await API.getMigrationStatus();
        const logs = await API.getMigrationLogs();

        // Update progress bar
        UI.updateProgress(status.completed, status.total, status.current_project);

        // Update project status list — show undo when migration done
        UI.renderProjectStatusList(status.projects, document.getElementById('project-status-list'), migrationDone);

        // Update logs
        UI.renderLogs(logs, document.getElementById('log-entries'));

        // Check for conflicts — only show modal once per project
        if (status.has_conflicts) {
            const conflictProject = status.projects.find(p => p.status === 'conflict');
            if (conflictProject && !conflictShownFor.has(conflictProject.project_id)) {
                conflictShownFor.add(conflictProject.project_id);
                UI.showConflictModal(conflictProject.project_id, conflictProject.project_name);
            }
        }

        // Check if migration is done
        if (!status.is_running && status.total > 0 && status.completed >= status.total) {
            stopPolling();
            migrationDone = true;
            if (status.summary) {
                UI.showSummary(status.summary);
            }
            document.getElementById('btn-migrate').disabled = false;

            // Show undo actions
            document.getElementById('undo-actions').style.display = 'flex';

            // Re-render with undo buttons
            UI.renderProjectStatusList(status.projects, document.getElementById('project-status-list'), true);
        }

    } catch (error) {
        console.error('Polling error:', error);
    }
}

// ==============================================================================
// Conflict Resolution
// ==============================================================================
async function resolveConflict(resolution) {
    const modal = document.getElementById('conflict-modal');
    const projectId = parseInt(modal.dataset.projectId);

    UI.hideConflictModal();

    try {
        await API.resolveConflict(projectId, resolution);
    } catch (error) {
        alert(`❌ Lỗi xử lý conflict: ${error.message}`);
    }
}

// ==============================================================================
// Undo
// ==============================================================================
async function undoAll() {
    if (!confirm('⚠️ Bạn chắc chắn muốn XÓA TẤT CẢ projects đã chuyển ở destination?')) return;

    try {
        const result = await API.undoAll();
        // Refresh logs để hiện quá trình undo
        const logs = await API.getMigrationLogs();
        UI.renderLogs(logs, document.getElementById('log-entries'));
        alert(result.message);
        // Refresh status
        const status = await API.getMigrationStatus();
        UI.renderProjectStatusList(status.projects, document.getElementById('project-status-list'), false);
        document.getElementById('undo-actions').style.display = 'none';
    } catch (error) {
        // Vẫn refresh logs kể cả khi lỗi
        try {
            const logs = await API.getMigrationLogs();
            UI.renderLogs(logs, document.getElementById('log-entries'));
        } catch (e) { }
        alert(`❌ Lỗi undo: ${error.message}`);
    }
}

async function undoProject(projectId) {
    if (!confirm('⚠️ Bạn chắc chắn muốn xóa project này ở destination?')) return;

    try {
        const result = await API.undoProject(projectId);
        // Refresh logs để hiện quá trình undo (snapshot restore etc)
        const logs = await API.getMigrationLogs();
        UI.renderLogs(logs, document.getElementById('log-entries'));
        alert(result.message);
        // Re-poll status
        await pollMigrationStatus();
    } catch (error) {
        try {
            const logs = await API.getMigrationLogs();
            UI.renderLogs(logs, document.getElementById('log-entries'));
        } catch (e) { }
        alert(`❌ Lỗi undo: ${error.message}`);
    }
}

// ==============================================================================
// Logs
// ==============================================================================
function clearLogs() {
    document.getElementById('log-entries').innerHTML = '';
}

// ==============================================================================
// Delete Group & Project
// ==============================================================================
async function deleteSourceProject(projectId, projectName) {
    if (!confirm(`⚠️ Bạn chắc chắn muốn xóa project "${projectName}" ở SOURCE?`)) return;
    const config = getSourceConfig();
    try {
        const result = await API.deleteSourceProject(projectId, config.type, config.url, config.token);
        alert(result.message || 'Đã xóa');
        await loadSourceGroups();
    } catch (error) {
        alert(`❌ Lỗi xóa: ${error.message}`);
    }
}

async function deleteSelectedProjects() {
    const selected = getSelectedProjects();
    if (selected.length === 0) return;
    if (!confirm(`⚠️ Bạn chắc chắn muốn xóa ${selected.length} projects đã chọn ở SOURCE?`)) return;

    const config = getSourceConfig();
    let success = 0;
    let fail = 0;

    for (const p of selected) {
        try {
            await API.deleteSourceProject(p.id, config.type, config.url, config.token);
            success++;
        } catch (e) {
            fail++;
        }
    }

    alert(`Xóa xong: ${success} thành công, ${fail} thất bại`);
    await loadSourceGroups();
}

async function deleteSourceGroup(groupId, groupName) {
    if (!confirm(`⚠️ Bạn chắc chắn muốn xóa group "${groupName}" ở SOURCE?`)) return;
    const config = getSourceConfig();
    try {
        // First try normal delete (checks if empty)
        const result = await API.deleteSourceGroup(groupId, config.type, config.url, config.token, false);
        if (result.deleted) {
            alert(`✅ Đã xóa group "${groupName}"`);
            await loadSourceGroups();
        } else if (result.empty === false) {
            // Group not empty → ask user
            const msg = `Group "${groupName}" chứa ${result.project_count || 0} projects và ${result.subgroup_count || 0} subgroups.\n\nBạn có muốn xóa TẤT CẢ nội dung bên trong?`;
            if (confirm(msg)) {
                const forceResult = await API.deleteSourceGroup(groupId, config.type, config.url, config.token, true);
                if (forceResult.deleted) {
                    alert(`✅ Đã xóa group "${groupName}" và tất cả nội dung`);
                    await loadSourceGroups();
                } else {
                    alert(`❌ Lỗi: ${forceResult.error || 'Không thể xóa'}`);
                }
            }
        } else if (result.error) {
            alert(`❌ Lỗi: ${result.error}`);
        }
    } catch (error) {
        alert(`❌ Lỗi xóa group: ${error.message}`);
    }
}

async function deleteDestProject(projectId, projectName) {
    if (!confirm(`⚠️ Bạn chắc chắn muốn xóa project "${projectName}" ở DESTINATION?`)) return;
    const config = getDestConfig();
    try {
        const result = await API.deleteDestProject(projectId, config.type, config.url, config.token);
        alert(result.message || 'Đã xóa');
        await loadDestGroups();
    } catch (error) {
        alert(`❌ Lỗi xóa: ${error.message}`);
    }
}

async function deleteDestGroup(groupId, groupName) {
    if (!confirm(`⚠️ Bạn chắc chắn muốn xóa group "${groupName}" ở DESTINATION?`)) return;
    const config = getDestConfig();
    try {
        const result = await API.deleteDestGroup(groupId, config.type, config.url, config.token, false);
        if (result.deleted) {
            alert(`✅ Đã xóa group "${groupName}"`);
            await loadDestGroups();
        } else if (result.empty === false) {
            const msg = `Group "${groupName}" chứa ${result.project_count || 0} projects và ${result.subgroup_count || 0} subgroups.\n\nBạn có muốn xóa TẤT CẢ nội dung bên trong?`;
            if (confirm(msg)) {
                const forceResult = await API.deleteDestGroup(groupId, config.type, config.url, config.token, true);
                if (forceResult.deleted) {
                    alert(`✅ Đã xóa group "${groupName}" và tất cả nội dung`);
                    await loadDestGroups();
                } else {
                    alert(`❌ Lỗi: ${forceResult.error || 'Không thể xóa'}`);
                }
            }
        } else if (result.error) {
            alert(`❌ Lỗi: ${result.error}`);
        }
    } catch (error) {
        alert(`❌ Lỗi xóa group: ${error.message}`);
    }
}
