interface SkeletonProps {
  className?: string;
  variant?: 'text' | 'circular' | 'rectangular';
  width?: string | number;
  height?: string | number;
}

export const Skeleton = ({ 
  className = '', 
  variant = 'rectangular',
  width,
  height 
}: SkeletonProps) => {
  const baseStyles = 'animate-pulse bg-gray-200 dark:bg-gray-700';
  
  const variantStyles = {
    text: 'rounded',
    circular: 'rounded-full',
    rectangular: 'rounded-lg',
  };

  const style: React.CSSProperties = {
    width: width ?? '100%',
    height: height ?? (variant === 'text' ? '1em' : '100%'),
  };

  return (
    <div 
      className={`${baseStyles} ${variantStyles[variant]} ${className}`}
      style={style}
    />
  );
};

// Pre-built skeleton components for common patterns
export const CardSkeleton = () => (
  <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6 space-y-4">
    <Skeleton height={24} width="60%" />
    <Skeleton height={40} />
    <div className="flex gap-2">
      <Skeleton height={20} width={80} />
      <Skeleton height={20} width={60} />
    </div>
  </div>
);

export const StatCardSkeleton = () => (
  <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6">
    <Skeleton height={16} width="40%" className="mb-2" />
    <Skeleton height={32} width="60%" />
  </div>
);

export const ChartSkeleton = () => (
  <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6">
    <Skeleton height={20} width="30%" className="mb-4" />
    <Skeleton height={200} />
  </div>
);

export const TableRowSkeleton = () => (
  <tr className="border-b border-gray-100 dark:border-gray-700">
    <td className="py-3 px-4"><Skeleton height={16} /></td>
    <td className="py-3 px-4"><Skeleton height={16} /></td>
    <td className="py-3 px-4"><Skeleton height={16} width={60} /></td>
    <td className="py-3 px-4"><Skeleton height={24} width={80} /></td>
  </tr>
);