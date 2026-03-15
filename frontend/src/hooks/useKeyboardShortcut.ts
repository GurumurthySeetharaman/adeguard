import { useEffect, useCallback } from 'react';

type KeyModifier = 'ctrl' | 'alt' | 'shift' | 'meta';

interface ShortcutOptions {
  key: string;
  modifiers?: KeyModifier[];
  callback: () => void;
  enabled?: boolean;
}

export const useKeyboardShortcut = ({
  key,
  modifiers = [],
  callback,
  enabled = true,
}: ShortcutOptions) => {
  const handleKeyDown = useCallback(
    (event: KeyboardEvent) => {
      if (!enabled) return;

      const ctrlRequired = modifiers.includes('ctrl');
      const altRequired = modifiers.includes('alt');
      const shiftRequired = modifiers.includes('shift');
      const metaRequired = modifiers.includes('meta');

      const ctrlPressed = event.ctrlKey || event.metaKey; // Support both Ctrl and Cmd
      const altPressed = event.altKey;
      const shiftPressed = event.shiftKey;
      const metaPressed = event.metaKey;

      const modifiersMatch =
        ctrlPressed === ctrlRequired &&
        altPressed === altRequired &&
        shiftPressed === shiftRequired &&
        (metaRequired ? metaPressed : true);

      if (modifiersMatch && event.key.toLowerCase() === key.toLowerCase()) {
        event.preventDefault();
        callback();
      }
    },
    [key, modifiers, callback, enabled]
  );

  useEffect(() => {
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [handleKeyDown]);
};