/**
 * API Module - Handles all API calls to backend.
 * Sprint 2: Thêm stats, undo, migrated endpoints.
 */

const API = {
    /**
     * Make API request with error handling.
     */
    async request(method, url, body = null) {
        const options = {
            method,
            headers: {
                'Content-Type': 'application/json',
            }
        };

        if (body) {
            options.body = JSON.stringify(body);
        }

        try {
            const response = await fetch(url, options);

            if (!response.ok) {
                let errorMsg = `HTTP ${response.status}`;
                try {
                    const errorData = await response.json();
                    errorMsg = errorData.detail || errorData.message || errorMsg;
                } catch (e) {
                    // ignore
                }
                throw new Error(errorMsg);
            }

            return await response.json();
        } catch (error) {
            if (error.message.includes('Failed to fetch')) {
                throw new Error('Không thể kết nối đến server');
            }
            throw error;
        }
    },

    // ==========================================
    // Source APIs
    // ==========================================

    async checkSourceConnection(sourceType, sourceUrl, sourceToken) {
        const params = new URLSearchParams({
            source_type: sourceType,
            source_url: sourceUrl,
            source_token: sourceToken
        });
        return this.request('GET', `/api/source/check?${params}`);
    },

    async getSourceGroups(sourceType, sourceUrl, sourceToken) {
        const params = new URLSearchParams({
            source_type: sourceType,
            source_url: sourceUrl,
            source_token: sourceToken
        });
        return this.request('GET', `/api/source/groups?${params}`);
    },

    async getSourceProjects(groupId, sourceType, sourceUrl, sourceToken) {
        const params = new URLSearchParams({
            source_type: sourceType,
            source_url: sourceUrl,
            source_token: sourceToken
        });
        return this.request('GET', `/api/source/groups/${groupId}/projects?${params}`);
    },

    async getSourceStats(sourceType, sourceUrl, sourceToken) {
        const params = new URLSearchParams({
            source_type: sourceType,
            source_url: sourceUrl,
            source_token: sourceToken
        });
        return this.request('GET', `/api/source/stats?${params}`);
    },

    async getSourceRootProjects(sourceType, sourceUrl, sourceToken) {
        const params = new URLSearchParams({
            source_type: sourceType,
            source_url: sourceUrl,
            source_token: sourceToken
        });
        return this.request('GET', `/api/source/projects?${params}`);
    },

    // ==========================================
    // Destination APIs
    // ==========================================

    async checkDestConnection(destType, destUrl, destToken) {
        const params = new URLSearchParams({
            dest_type: destType,
            dest_url: destUrl,
            dest_token: destToken
        });
        return this.request('GET', `/api/dest/check?${params}`);
    },

    async getDestGroups(destType, destUrl, destToken) {
        const params = new URLSearchParams({
            dest_type: destType,
            dest_url: destUrl,
            dest_token: destToken
        });
        return this.request('GET', `/api/dest/groups?${params}`);
    },

    async getDestRootProjects(destType, destUrl, destToken) {
        const params = new URLSearchParams({
            dest_type: destType,
            dest_url: destUrl,
            dest_token: destToken
        });
        return this.request('GET', `/api/dest/projects?${params}`);
    },

    async createDestGroup(name, parentId, description, destType, destUrl, destToken) {
        const params = new URLSearchParams({
            dest_type: destType,
            dest_url: destUrl,
            dest_token: destToken
        });
        return this.request('POST', `/api/dest/groups?${params}`, {
            name,
            parent_id: parentId || null,
            description: description || ''
        });
    },

    async getDestStats(destType, destUrl, destToken) {
        const params = new URLSearchParams({
            dest_type: destType,
            dest_url: destUrl,
            dest_token: destToken
        });
        return this.request('GET', `/api/dest/stats?${params}`);
    },

    async getDestProjects(groupId, destType, destUrl, destToken) {
        const params = new URLSearchParams({
            dest_type: destType,
            dest_url: destUrl,
            dest_token: destToken
        });
        return this.request('GET', `/api/dest/groups/${groupId}/projects?${params}`);
    },

    // ==========================================
    // Migration APIs
    // ==========================================

    async startMigration(request) {
        return this.request('POST', '/api/migration/start', request);
    },

    async getMigrationStatus() {
        return this.request('GET', '/api/migration/status');
    },

    async resolveConflict(projectId, resolution) {
        return this.request('POST', '/api/migration/resolve-conflict', {
            project_id: projectId,
            resolution: resolution
        });
    },

    async getMigrationLogs() {
        return this.request('GET', '/api/migration/logs');
    },

    async getMigratedProjects() {
        return this.request('GET', '/api/migration/migrated');
    },

    async undoAll() {
        return this.request('POST', '/api/migration/undo-all');
    },

    async undoProject(projectId) {
        return this.request('POST', `/api/migration/undo/${projectId}`);
    },

    // ==========================================
    // Delete APIs (Source + Dest)
    // ==========================================

    async deleteSourceProject(projectId, sourceType, sourceUrl, sourceToken) {
        const params = new URLSearchParams({
            source_type: sourceType,
            source_url: sourceUrl,
            source_token: sourceToken
        });
        return this.request('DELETE', `/api/source/projects/${projectId}?${params}`);
    },

    async deleteSourceGroup(groupId, sourceType, sourceUrl, sourceToken, force = false) {
        const params = new URLSearchParams({
            source_type: sourceType,
            source_url: sourceUrl,
            source_token: sourceToken,
            force: force.toString()
        });
        return this.request('DELETE', `/api/source/groups/${groupId}?${params}`);
    },

    async deleteDestProject(projectId, destType, destUrl, destToken) {
        const params = new URLSearchParams({
            dest_type: destType,
            dest_url: destUrl,
            dest_token: destToken
        });
        return this.request('DELETE', `/api/dest/projects/${projectId}?${params}`);
    },

    async deleteDestGroup(groupId, destType, destUrl, destToken, force = false) {
        const params = new URLSearchParams({
            dest_type: destType,
            dest_url: destUrl,
            dest_token: destToken,
            force: force.toString()
        });
        return this.request('DELETE', `/api/dest/groups/${groupId}?${params}`);
    }
};
