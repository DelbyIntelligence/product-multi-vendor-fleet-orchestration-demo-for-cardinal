import { AlertCircle } from 'lucide-react';

interface ErrorMessageProps {
  title?: string;
  message: string;
  onRetry?: () => void;
}

export function ErrorMessage({ title = 'Error', message, onRetry }: ErrorMessageProps) {
  return (
    <div className="card border-cardinal-200 dark:border-cardinal-800 bg-cardinal-50 dark:bg-cardinal-900/20">
      <div className="flex items-start space-x-3">
        <AlertCircle className="w-6 h-6 text-cardinal-600 dark:text-cardinal-400 flex-shrink-0 mt-0.5" />
        <div className="flex-1">
          <h3 className="font-semibold text-cardinal-900 dark:text-cardinal-100 mb-1">
            {title}
          </h3>
          <p className="text-sm text-cardinal-700 dark:text-cardinal-300">
            {message}
          </p>
          {onRetry && (
            <button
              onClick={onRetry}
              className="mt-3 btn-secondary text-sm"
            >
              Try Again
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
