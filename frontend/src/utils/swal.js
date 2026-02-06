import Swal from 'sweetalert2';

/**
 * Show a confirmation dialog. Returns a promise that resolves to true if confirmed, false if cancelled.
 */
export async function confirm(options) {
  const { danger, ...rest } = options;
  const result = await Swal.fire({
    showCancelButton: true,
    confirmButtonColor: danger ? '#dc2626' : '#2563eb',
    cancelButtonColor: '#6b7280',
    ...rest,
  });
  return result.isConfirmed;
}

/**
 * Confirm delete document
 */
export async function confirmDeleteDocument(docName) {
  return confirm({
    title: 'Delete document',
    html: `Delete "${docName}"? This only removes it from the dashboard.`,
    icon: 'warning',
    confirmButtonText: 'Delete',
    cancelButtonText: 'Cancel',
    danger: true,
  });
}

/**
 * Confirm clear conversation
 */
export async function confirmClearConversation() {
  return confirm({
    title: 'Clear conversation',
    text: 'Clear all messages? This cannot be undone.',
    icon: 'warning',
    confirmButtonText: 'Clear',
    cancelButtonText: 'Cancel',
    danger: true,
  });
}

/**
 * Confirm cancel ingestion job
 */
export async function confirmCancelJob(filename) {
  return confirm({
    title: 'Cancel job',
    text: `Cancel processing for "${filename || 'this file'}"?`,
    icon: 'question',
    confirmButtonText: 'Cancel job',
    cancelButtonText: 'Keep processing',
    danger: true,
  });
}
