/**
 * Sidebar Navigation - Modern AI platform style
 */
import { Button } from './ui/button';
import { cn } from '@/lib/utils';
import {
  LayoutDashboard,
  MessageSquare,
  BarChart3,
  Settings,
  FileText,
  Zap,
} from 'lucide-react';
import { ThemeToggle } from './ThemeToggle';

const navigation = [
  { name: 'Dashboard', icon: LayoutDashboard, href: '#dashboard' },
  { name: 'Chat', icon: MessageSquare, href: '#chat' },
  { name: 'Analytics', icon: BarChart3, href: '#analytics' },
  { name: 'Reports', icon: FileText, href: '#reports' },
  { name: 'Settings', icon: Settings, href: '#settings' },
];

export default function Sidebar({ activeSection, onSectionChange }) {
  return (
    <div className="w-64 bg-card border-r border-border h-screen fixed left-0 top-0 flex flex-col">
      {/* Logo */}
      <div className="p-6 border-b border-border">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 bg-primary rounded-lg flex items-center justify-center">
            <Zap className="h-5 w-5 text-primary-foreground" />
          </div>
          <div>
            <h1 className="font-bold text-lg">Medical AI</h1>
            <p className="text-xs text-muted-foreground">Insights Platform</p>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 p-4 space-y-1">
        {navigation.map((item) => {
          const Icon = item.icon;
          const isActive = activeSection === item.href.replace('#', '');
          return (
            <Button
              key={item.name}
              variant={isActive ? 'default' : 'ghost'}
              className={cn(
                'w-full justify-start gap-3',
                isActive && 'bg-primary text-primary-foreground'
              )}
              onClick={() => onSectionChange(item.href.replace('#', ''))}
            >
              <Icon className="h-5 w-5" />
              {item.name}
            </Button>
          );
        })}
      </nav>

      {/* Footer */}
      <div className="p-4 border-t border-border space-y-3">
        <div className="flex items-center justify-center">
          <ThemeToggle />
        </div>
        <div className="text-xs text-muted-foreground text-center">
          Version 0.2.0
        </div>
      </div>
    </div>
  );
}

