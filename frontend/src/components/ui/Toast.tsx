// frontend/src/components/ui/Toast.tsx
import toast, { Toaster, DefaultToastOptions } from 'react-hot-toast';

export const toastConfig: DefaultToastOptions = {
  duration: 4000,
  style: {
    background: 'var(--bg-elevated)',
    color: 'var(--text-primary)',
    border: '1px solid var(--border)',
    borderRadius: '0.75rem',
    boxShadow: 'var(--shadow-card)',
    fontSize: '0.875rem',
    fontWeight: 500,
  },
  success: {
    iconTheme: {
      primary: '#34d399',
      secondary: '#0a1628',
    },
  },
  error: {
    iconTheme: {
      primary: '#f87171',
      secondary: '#0a1628',
    },
  },
};

export function BiomedicalToaster() {
  return (
    <Toaster
      position="top-right"
      toastOptions={toastConfig}
      containerStyle={{
        top: 60,
      }}
    />
  );
}

export const notify = {
  success: (msg: string) => toast.success(msg),
  error: (msg: string) => toast.error(msg),
  info: (msg: string) =>
    toast(msg, {
      icon: 'ℹ️',
    }),
};

export default BiomedicalToaster;
