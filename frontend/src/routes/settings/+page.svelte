<script lang="ts">
  import { onMount } from "svelte";
  import { api } from "$lib/api";
  import { userState } from "$lib/state/user.svelte";
  import { toast } from "$lib/toast.svelte";

  // Profile State
  let username = $state("");
  let email = $state("");

  // Preferences State
  let theme = $state("deep-black");

  // Password State
  let currentPassword = $state("");
  let newPassword = $state("");
  let confirmPassword = $state("");

  // Storage Info
  let storageInfo = $state({ used: 0, total: 5 * 1024 * 1024 * 1024 }); // 5GB default

  // Loading States
  let loadingProfile = $state(true);
  let savingProfile = $state(false);
  let savingPassword = $state(false);
  let exportingData = $state(false);

  function formatBytes(bytes: number): string {
    if (bytes === 0) return "0 B";
    const k = 1024;
    const sizes = ["B", "KB", "MB", "GB"];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + " " + sizes[i];
  }

  async function loadProfile() {
    try {
      loadingProfile = true;
      const user = await api.get<any>("/users/me");
      username = user.username || "";
      email = user.email || "";
      theme = user.settings?.theme || "deep-black";
      userState.current = user;
    } catch (e) {
      toast.error("Failed to load profile");
    } finally {
      loadingProfile = false;
    }
  }

  async function loadStorageInfo() {
    try {
      const metrics = await api.get<any>("/system/metrics");
      if (metrics.storage) {
        storageInfo = {
          used: metrics.storage.used_bytes || 0,
          total: metrics.storage.total_bytes || 5 * 1024 * 1024 * 1024,
        };
      }
    } catch (e) {
      // Silently fail, not critical
    }
  }

  async function saveProfile() {
    if (savingProfile) return;

    try {
      savingProfile = true;
      await api.patch("/users/me", { theme });
      toast.success("Settings saved");
    } catch (e: any) {
      toast.error(e.message || "Failed to save settings");
    } finally {
      savingProfile = false;
    }
  }

  async function changePassword() {
    if (savingPassword) return;

    if (!newPassword || newPassword.length < 8) {
      toast.error("Password must be at least 8 characters");
      return;
    }

    if (newPassword !== confirmPassword) {
      toast.error("Passwords do not match");
      return;
    }

    try {
      savingPassword = true;
      await api.patch("/users/me", { password: newPassword });
      toast.success("Password changed successfully");
      currentPassword = "";
      newPassword = "";
      confirmPassword = "";
    } catch (e: any) {
      toast.error(e.message || "Failed to change password");
    } finally {
      savingPassword = false;
    }
  }

  async function exportData() {
    if (exportingData) return;

    try {
      exportingData = true;
      toast.info("Preparing export...");
      // This would normally trigger a backend export
      // For now, just simulate
      await new Promise((r) => setTimeout(r, 1500));
      toast.success("Export feature coming soon!");
    } finally {
      exportingData = false;
    }
  }

  async function handleLogout() {
    try {
      await api.post("/auth/logout", {});
    } catch (e) {
      // Ignore errors
    }
    userState.current = null;
    window.location.href = "/login";
  }

  async function handleDeleteAccount() {
    const confirmed = confirm(
      "⚠️ DELETE ACCOUNT\n\n" +
        "This will permanently delete:\n" +
        "• All your contacts\n" +
        "• All your calendar events\n" +
        "• All your tasks\n" +
        "• All your journal entries\n\n" +
        "This action CANNOT be undone.\n\n" +
        "Type 'DELETE' to confirm.",
    );

    if (!confirmed) return;

    const input = prompt("Type DELETE to confirm account deletion:");
    if (input !== "DELETE") {
      toast.error("Account deletion cancelled");
      return;
    }

    try {
      await api.del("/users/me");
      toast.success("Account deleted");
      window.location.href = "/setup";
    } catch (e: any) {
      toast.error(e.message || "Failed to delete account");
    }
  }

  onMount(() => {
    loadProfile();
    loadStorageInfo();
  });
</script>

<div class="settings-page">
  <header class="page-header">
    <h1>Settings</h1>
    <p>Manage your account and preferences</p>
  </header>

  <div class="settings-grid">
    <!-- Profile Section -->
    <section class="settings-card">
      <div class="card-header">
        <div class="icon-box blue">
          <svg
            width="20"
            height="20"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
          >
            <path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2" />
            <circle cx="12" cy="7" r="4" />
          </svg>
        </div>
        <div>
          <h2>Profile</h2>
          <p>Your account information</p>
        </div>
      </div>

      {#if loadingProfile}
        <div class="skeleton-rows">
          <div class="skeleton h-10 w-full"></div>
          <div class="skeleton h-10 w-full"></div>
        </div>
      {:else}
        <div class="card-content">
          <div class="info-row">
            <span class="label">Username</span>
            <span class="value">{username}</span>
          </div>
          <div class="info-row">
            <span class="label">Email</span>
            <span class="value">{email || "Not set"}</span>
          </div>
        </div>
      {/if}
    </section>

    <!-- Appearance Section -->
    <section class="settings-card">
      <div class="card-header">
        <div class="icon-box purple">
          <svg
            width="20"
            height="20"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
          >
            <circle cx="12" cy="12" r="5" />
            <path
              d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"
            />
          </svg>
        </div>
        <div>
          <h2>Appearance</h2>
          <p>Customize your interface</p>
        </div>
      </div>

      <div class="card-content">
        <div class="form-group">
          <label for="theme">Theme</label>
          <div class="theme-options">
            <button
              class="theme-option"
              class:selected={theme === "deep-black"}
              onclick={() => (theme = "deep-black")}
            >
              <div class="theme-preview deep-black"></div>
              <span>Deep Black</span>
            </button>
            <button
              class="theme-option"
              class:selected={theme === "midnight-blue"}
              onclick={() => (theme = "midnight-blue")}
            >
              <div class="theme-preview midnight-blue"></div>
              <span>Midnight Blue</span>
            </button>
            <button
              class="theme-option"
              class:selected={theme === "forest-dark"}
              onclick={() => (theme = "forest-dark")}
            >
              <div class="theme-preview forest-dark"></div>
              <span>Forest Dark</span>
            </button>
          </div>
        </div>

        <div class="card-actions">
          <button
            class="btn-primary"
            onclick={saveProfile}
            disabled={savingProfile}
          >
            {savingProfile ? "Saving..." : "Save Preferences"}
          </button>
        </div>
      </div>
    </section>

    <!-- Security Section -->
    <section class="settings-card">
      <div class="card-header">
        <div class="icon-box amber">
          <svg
            width="20"
            height="20"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
          >
            <rect x="3" y="11" width="18" height="11" rx="2" ry="2" />
            <path d="M7 11V7a5 5 0 0110 0v4" />
          </svg>
        </div>
        <div>
          <h2>Security</h2>
          <p>Protect your account</p>
        </div>
      </div>

      <div class="card-content">
        <div class="form-group">
          <label for="new-password">New Password</label>
          <input
            id="new-password"
            type="password"
            bind:value={newPassword}
            placeholder="Enter new password"
          />
        </div>
        <div class="form-group">
          <label for="confirm-password">Confirm Password</label>
          <input
            id="confirm-password"
            type="password"
            bind:value={confirmPassword}
            placeholder="Confirm new password"
          />
        </div>

        <div class="card-actions">
          <button
            class="btn-secondary"
            onclick={changePassword}
            disabled={savingPassword || !newPassword}
          >
            {savingPassword ? "Updating..." : "Change Password"}
          </button>
        </div>
      </div>
    </section>

    <!-- Storage Section -->
    <section class="settings-card">
      <div class="card-header">
        <div class="icon-box green">
          <svg
            width="20"
            height="20"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
          >
            <path
              d="M22 19a2 2 0 01-2 2H4a2 2 0 01-2-2V5a2 2 0 012-2h5l2 3h9a2 2 0 012 2z"
            />
          </svg>
        </div>
        <div>
          <h2>Storage</h2>
          <p>Your data usage</p>
        </div>
      </div>

      <div class="card-content">
        <div class="storage-info">
          <div class="storage-bar">
            <div
              class="storage-used"
              style="width: {Math.min(
                (storageInfo.used / storageInfo.total) * 100,
                100,
              )}%"
            ></div>
          </div>
          <div class="storage-text">
            <span>{formatBytes(storageInfo.used)} used</span>
            <span>of {formatBytes(storageInfo.total)}</span>
          </div>
        </div>

        <div class="card-actions">
          <button
            class="btn-secondary"
            onclick={exportData}
            disabled={exportingData}
          >
            <svg
              width="16"
              height="16"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
            >
              <path
                d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4M7 10l5 5 5-5M12 15V3"
              />
            </svg>
            {exportingData ? "Preparing..." : "Export My Data"}
          </button>
        </div>
      </div>
    </section>

    <!-- Session Section -->
    <section class="settings-card">
      <div class="card-header">
        <div class="icon-box cyan">
          <svg
            width="20"
            height="20"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
          >
            <path
              d="M15 3h4a2 2 0 012 2v14a2 2 0 01-2 2h-4M10 17l5-5-5-5M15 12H3"
            />
          </svg>
        </div>
        <div>
          <h2>Session</h2>
          <p>Manage your login</p>
        </div>
      </div>

      <div class="card-content">
        <button class="btn-logout" onclick={handleLogout}>
          <svg
            width="18"
            height="18"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
          >
            <path
              d="M9 21H5a2 2 0 01-2-2V5a2 2 0 012-2h4M16 17l5-5-5-5M21 12H9"
            />
          </svg>
          Log Out
        </button>
      </div>
    </section>

    <!-- Devices & Sync Section -->
    <section class="settings-card">
      <div class="card-header">
        <div class="icon-box cyan">
          <svg
            width="20"
            height="20"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
          >
            <rect x="5" y="2" width="14" height="20" rx="2" ry="2"></rect>
            <line x1="12" y1="18" x2="12.01" y2="18"></line>
          </svg>
        </div>
        <div>
          <h2>Devices & Sync</h2>
          <p>Connect phones and apps</p>
        </div>
      </div>
      <div class="card-content">
        <a href="/settings/devices" class="btn-secondary">
          <svg
            width="18"
            height="18"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
          >
            <path d="M12 5v14M5 12h14"></path>
          </svg>
          Manage Client Tokens
        </a>
      </div>
    </section>

    <!-- Danger Zone -->
    <section class="settings-card danger">
      <div class="card-header">
        <div class="icon-box red">
          <svg
            width="20"
            height="20"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
          >
            <path
              d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z"
            />
            <line x1="12" y1="9" x2="12" y2="13" />
            <line x1="12" y1="17" x2="12.01" y2="17" />
          </svg>
        </div>
        <div>
          <h2>Danger Zone</h2>
          <p>Irreversible actions</p>
        </div>
      </div>

      <div class="card-content">
        <p class="danger-warning">
          Deleting your account will permanently remove all your data including
          contacts, calendar events, tasks, and journal entries. This action
          cannot be undone.
        </p>
        <button class="btn-danger" onclick={handleDeleteAccount}>
          <svg
            width="16"
            height="16"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
          >
            <path
              d="M3 6h18M19 6v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6M8 6V4a2 2 0 012-2h4a2 2 0 012 2v2"
            />
          </svg>
          Delete Account
        </button>
      </div>
    </section>
  </div>
</div>

<style>
  .settings-page {
    max-width: 900px;
    margin: 0 auto;
    padding: 2rem;
  }

  .page-header {
    margin-bottom: 2rem;
  }

  .page-header h1 {
    font-size: 1.75rem;
    font-weight: 600;
    color: #fff;
    margin: 0 0 0.25rem;
  }

  .page-header p {
    font-size: 0.9375rem;
    color: #71717a;
    margin: 0;
  }

  .settings-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 1.25rem;
  }

  @media (max-width: 768px) {
    .settings-grid {
      grid-template-columns: 1fr;
    }
  }

  .settings-card {
    background: #09090b;
    border: 1px solid #27272a;
    border-radius: 12px;
    overflow: hidden;
  }

  .settings-card.danger {
    border-color: rgba(239, 68, 68, 0.3);
  }

  .card-header {
    display: flex;
    align-items: center;
    gap: 1rem;
    padding: 1rem;
    border-bottom: 1px solid #27272a;
  }

  .icon-box {
    width: 40px;
    height: 40px;
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }

  .icon-box.blue {
    background: rgba(59, 130, 246, 0.15);
    color: #3b82f6;
  }
  .icon-box.purple {
    background: rgba(139, 92, 246, 0.15);
    color: #8b5cf6;
  }
  .icon-box.amber {
    background: rgba(245, 158, 11, 0.15);
    color: #f59e0b;
  }
  .icon-box.green {
    background: rgba(16, 185, 129, 0.15);
    color: #10b981;
  }
  .icon-box.cyan {
    background: rgba(6, 182, 212, 0.15);
    color: #06b6d4;
  }
  .icon-box.red {
    background: rgba(239, 68, 68, 0.15);
    color: #ef4444;
  }

  .card-header h2 {
    font-size: 1rem;
    font-weight: 600;
    color: #fff;
    margin: 0;
  }

  .card-header p {
    font-size: 0.8125rem;
    color: #71717a;
    margin: 0;
  }

  .card-content {
    padding: 1rem;
  }

  .info-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.75rem 0;
    border-bottom: 1px solid #1a1a1a;
  }

  .info-row:last-child {
    border-bottom: none;
  }

  .info-row .label {
    font-size: 0.875rem;
    color: #71717a;
  }

  .info-row .value {
    font-size: 0.875rem;
    color: #fff;
    font-weight: 500;
  }

  .form-group {
    margin-bottom: 1rem;
  }

  .form-group label {
    display: block;
    font-size: 0.8125rem;
    font-weight: 500;
    color: #a1a1aa;
    margin-bottom: 0.5rem;
  }

  .form-group input {
    width: 100%;
    background: #000;
    border: 1px solid #27272a;
    border-radius: 8px;
    padding: 0.625rem 0.875rem;
    font-size: 0.875rem;
    color: #fff;
    outline: none;
    transition: border-color 0.15s;
  }

  .form-group input:focus {
    border-color: #3b82f6;
  }

  .form-group input::placeholder {
    color: #52525b;
  }

  .theme-options {
    display: flex;
    gap: 0.75rem;
  }

  .theme-option {
    flex: 1;
    padding: 0.75rem;
    background: #000;
    border: 2px solid #27272a;
    border-radius: 10px;
    cursor: pointer;
    transition: all 0.15s;
  }

  .theme-option:hover {
    border-color: #3f3f46;
  }

  .theme-option.selected {
    border-color: #3b82f6;
  }

  .theme-preview {
    width: 100%;
    height: 32px;
    border-radius: 6px;
    margin-bottom: 0.5rem;
  }

  .theme-preview.deep-black {
    background: linear-gradient(135deg, #000, #09090b);
  }
  .theme-preview.midnight-blue {
    background: linear-gradient(135deg, #0f172a, #1e293b);
  }
  .theme-preview.forest-dark {
    background: linear-gradient(135deg, #052e16, #14532d);
  }

  .theme-option span {
    font-size: 0.75rem;
    color: #a1a1aa;
  }

  .card-actions {
    margin-top: 1rem;
    padding-top: 1rem;
    border-top: 1px solid #1a1a1a;
  }

  .btn-primary {
    width: 100%;
    padding: 0.625rem 1rem;
    background: #fff;
    border: none;
    border-radius: 8px;
    font-size: 0.875rem;
    font-weight: 600;
    color: #000;
    cursor: pointer;
    transition: background 0.15s;
  }

  .btn-primary:hover:not(:disabled) {
    background: #e5e5e5;
  }

  .btn-primary:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }

  .btn-secondary {
    width: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0.5rem;
    padding: 0.625rem 1rem;
    background: transparent;
    border: 1px solid #27272a;
    border-radius: 8px;
    font-size: 0.875rem;
    font-weight: 500;
    color: #a1a1aa;
    cursor: pointer;
    transition: all 0.15s;
  }

  .btn-secondary:hover:not(:disabled) {
    background: #27272a;
    color: #fff;
  }

  .btn-secondary:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }

  .btn-logout {
    width: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0.5rem;
    padding: 0.75rem 1rem;
    background: transparent;
    border: 1px solid #27272a;
    border-radius: 8px;
    font-size: 0.9375rem;
    font-weight: 500;
    color: #fff;
    cursor: pointer;
    transition: all 0.15s;
  }

  .btn-logout:hover {
    background: #27272a;
  }

  .btn-danger {
    width: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0.5rem;
    padding: 0.625rem 1rem;
    background: rgba(239, 68, 68, 0.1);
    border: 1px solid rgba(239, 68, 68, 0.3);
    border-radius: 8px;
    font-size: 0.875rem;
    font-weight: 500;
    color: #ef4444;
    cursor: pointer;
    transition: all 0.15s;
  }

  .btn-danger:hover {
    background: rgba(239, 68, 68, 0.2);
    border-color: #ef4444;
  }

  .danger-warning {
    font-size: 0.8125rem;
    color: #71717a;
    line-height: 1.5;
    margin: 0 0 1rem;
  }

  .storage-info {
    margin-bottom: 0.5rem;
  }

  .storage-bar {
    height: 8px;
    background: #27272a;
    border-radius: 4px;
    overflow: hidden;
    margin-bottom: 0.5rem;
  }

  .storage-used {
    height: 100%;
    background: linear-gradient(90deg, #3b82f6, #8b5cf6);
    border-radius: 4px;
    transition: width 0.3s;
  }

  .storage-text {
    display: flex;
    justify-content: space-between;
    font-size: 0.75rem;
    color: #71717a;
  }

  .skeleton-rows {
    padding: 1rem;
    display: flex;
    flex-direction: column;
    gap: 0.75rem;
  }

  .skeleton {
    background: #27272a;
    border-radius: 6px;
    animation: pulse 1.5s ease-in-out infinite;
  }

  @keyframes pulse {
    0%,
    100% {
      opacity: 0.4;
    }
    50% {
      opacity: 0.7;
    }
  }

  .h-10 {
    height: 40px;
  }
  .w-full {
    width: 100%;
  }
</style>
