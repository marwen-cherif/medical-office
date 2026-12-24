import type { LucideIcon } from 'lucide-react';
import { ChevronUp, Sparkles } from 'lucide-react';
import { Button } from '@/components/ui/button';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Tooltip } from '@/components/common/Tooltip';
import { ShortcutKeys } from '@/components/common/Kbd';
import { cn } from '@/lib/utils';

export interface ActionItem {
  key?: string;
  label: string;
  icon?: LucideIcon;
  shortcut?: string;
  onClick?: () => void;
  disabled?: boolean;
  tone?: 'default' | 'teal' | 'blue' | 'green' | 'amber' | 'purple' | 'red';
}

export interface ActionGroup {
  label?: string;
  items: ActionItem[];
}

export interface FloatingActionsMenuProps {
  label?: string;
  tooltipLabel?: string;
  primaryActions?: ActionItem[];
  groups: ActionGroup[];
  className?: string;
}

const TONE_CLASSES: Record<NonNullable<ActionItem['tone']>, string> = {
  default: 'text-muted',
  teal: 'text-teal-dark',
  blue: 'text-blue-600',
  green: 'text-emerald-600',
  amber: 'text-amber-600',
  purple: 'text-purple-600',
  red: 'text-red',
};

export function FloatingActionsMenu({
  label = 'Actions',
  tooltipLabel = 'Actions rapides',
  primaryActions,
  groups,
  className,
}: FloatingActionsMenuProps) {
  return (
    <div className={cn('fixed bottom-6 right-6 z-30 flex flex-col items-end gap-2.5', className)}>
      {primaryActions && primaryActions.length > 0 && (
        <div className="flex flex-col items-end gap-2">
          {primaryActions.map((action, idx) => {
            const Icon = action.icon;
            const toneClass = action.tone ? TONE_CLASSES[action.tone] : 'text-muted';
            return (
              <Tooltip key={action.key || idx} label={action.label} shortcut={action.shortcut} side="left">
                <Button
                  variant="secondary"
                  onClick={action.onClick}
                  disabled={action.disabled}
                  className="h-10 gap-2 rounded-full border border-line bg-white shadow-lg hover:bg-bg px-4 transition-all duration-150 hover:scale-105 active:scale-95 cursor-pointer text-ink font-medium text-xs"
                >
                  {Icon && <Icon className={cn('size-4 shrink-0', toneClass)} />}
                  <span>{action.label}</span>
                </Button>
              </Tooltip>
            );
          })}
        </div>
      )}

      <DropdownMenu>
        <Tooltip label={tooltipLabel} side="left">
          <DropdownMenuTrigger asChild>
            <Button
              size="lg"
              className="h-12 gap-2.5 rounded-full bg-navy hover:bg-navy/90 text-white px-5 shadow-xl transition-all duration-200 hover:scale-105 active:scale-95 cursor-pointer"
            >
              <Sparkles className="size-5 text-amber-300 animate-pulse" />
              <span className="font-semibold text-sm">{label}</span>
              <ChevronUp className="size-4 opacity-80" />
            </Button>
          </DropdownMenuTrigger>
        </Tooltip>
        <DropdownMenuContent
          align="end"
          side="top"
          sideOffset={8}
          className="w-64 p-1.5 shadow-2xl border-line"
        >
          {groups.map((group, groupIdx) => (
            <div key={groupIdx}>
              {groupIdx > 0 && <DropdownMenuSeparator className="my-1" />}
              {group.label && (
                <DropdownMenuLabel className="px-2 py-1 text-[11px] font-bold uppercase tracking-wider text-muted">
                  {group.label}
                </DropdownMenuLabel>
              )}
              {group.items.map((item, itemIdx) => {
                const Icon = item.icon;
                const toneClass = item.tone ? TONE_CLASSES[item.tone] : 'text-muted';
                return (
                  <DropdownMenuItem
                    key={item.key || itemIdx}
                    onClick={item.onClick}
                    disabled={item.disabled}
                    className="gap-2.5 py-2 cursor-pointer"
                  >
                    {Icon && <Icon className={cn('size-4 shrink-0', toneClass)} />}
                    <span className="flex-1 font-medium text-ink">{item.label}</span>
                    {item.shortcut && <ShortcutKeys keys={item.shortcut} />}
                  </DropdownMenuItem>
                );
              })}
            </div>
          ))}
        </DropdownMenuContent>
      </DropdownMenu>
    </div>
  );
}
