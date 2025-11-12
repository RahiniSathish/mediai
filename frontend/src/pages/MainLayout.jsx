/**
 * MainLayout - Modern AI platform layout with sidebar
 */
import { useState } from 'react';
import Sidebar from '../components/Sidebar';
import Dashboard from './Dashboard';
import ChatInterface from '../components/ChatInterface';

export default function MainLayout() {
  const [activeSection, setActiveSection] = useState('dashboard');

  const renderContent = () => {
    switch (activeSection) {
      case 'dashboard':
        return <Dashboard />;
      case 'chat':
        return (
          <div className="h-screen">
            <ChatInterface />
          </div>
        );
      case 'analytics':
        return (
          <div className="p-6">
            <h1 className="text-3xl font-bold mb-6">Analytics</h1>
            <p className="text-muted-foreground">Advanced analytics coming soon...</p>
          </div>
        );
      case 'reports':
        return (
          <div className="p-6">
            <h1 className="text-3xl font-bold mb-6">Reports</h1>
            <p className="text-muted-foreground">Report generation coming soon...</p>
          </div>
        );
      case 'settings':
        return (
          <div className="p-6">
            <h1 className="text-3xl font-bold mb-6">Settings</h1>
            <p className="text-muted-foreground">Settings coming soon...</p>
          </div>
        );
      default:
        return <Dashboard />;
    }
  };

  return (
    <div className="flex h-screen bg-background overflow-hidden">
      <Sidebar activeSection={activeSection} onSectionChange={setActiveSection} />
      <main className="flex-1 overflow-y-auto ml-64">
        {renderContent()}
      </main>
    </div>
  );
}

