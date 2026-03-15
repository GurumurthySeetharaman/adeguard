import { useState } from 'react';
import { Copy, Check } from 'lucide-react';
import { useClipboard } from '../../hooks/useClipboard';

interface CopyButtonProps {
  text: string;
  className?: string;
  size?: 'sm' | 'md';
  onCopy?: () => void;
}

export const CopyButton = ({ text, className = '', size = 'md', onCopy }: CopyButtonProps) => {
  const { copy, copied } = useClipboard();
  const [showTooltip, setShowTooltip] = useState(false);

  const handleCopy = async () => {
    const success = await copy(text);
    if (success && onCopy) {
      onCopy();
    }
    setShowTooltip(true);
    setTimeout(() => setShowTooltip(false), 2000);
  };

  const iconSize = size === 'sm' ? 'h-3.5 w-3.5' : 'h-4 w-4';
  const buttonSize = size === 'sm' ? 'p-1.5' : 'p-2';

  return (
    <div className="relative inline-block">
      <button
        onClick={handleCopy}
        className={`${buttonSize} rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors ${className}`}
        title="Copy to clipboard"
      >
        {copied ? (
          <Check className={`${iconSize} text-green-500`} />
        ) : (
          <Copy className={`${iconSize} text-gray-500`} />
        )}
      </button>
      
      {/* Tooltip */}
      {showTooltip && (
        <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 px-2 py-1 bg-gray-900 text-white text-xs rounded whitespace-nowrap">
          {copied ? 'Copied!' : 'Copy'}
        </div>
      )}
    </div>
  );
};