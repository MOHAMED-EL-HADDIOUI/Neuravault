'use client';

import React, { useState } from 'react';
import { useRouter } from 'next/navigation';
import { Brain, ArrowRight, ArrowLeft, Check, Upload, Link as LinkIcon, FileText, Mail, Loader2, Search } from 'lucide-react';
import { createVault } from '@/lib/api';
import { logger } from '@/lib/logger';

interface OnboardingStep {
  title: string;
  description: string;
  icon: React.ReactNode;
}

const steps: OnboardingStep[] = [
  {
    title: 'Welcome to Neuravault',
    description: 'Your AI-powered personal knowledge operating system. Store everything, forget nothing, understand everything.',
    icon: <Brain className="w-16 h-16 text-primary" />,
  },
  {
    title: 'Create Your First Vault',
    description: 'A vault is where you store related knowledge. Think of it as a folder for a specific topic or project.',
    icon: <FileText className="w-16 h-16 text-primary" />,
  },
  {
    title: 'Connect Your Gmail (Optional)',
    description: 'Import emails to your knowledge vault. We\'ll only read what you explicitly allow.',
    icon: <Mail className="w-16 h-16 text-primary" />,
  },
  {
    title: 'Install Browser Extension',
    description: 'Clip web pages and articles directly to your vault with one click.',
    icon: <LinkIcon className="w-16 h-16 text-primary" />,
  },
];

export default function OnboardingPage() {
  const router = useRouter();
  const [currentStep, setCurrentStep] = useState(0);
  const [vaultName, setVaultName] = useState('');
  const [vaultDescription, setVaultDescription] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const handleCreateVault = async () => {
    if (!vaultName.trim()) return;
    setIsLoading(true);
    try {
      const vault = await createVault(vaultName, vaultDescription || undefined);
      router.push(`/vault/${vault.id}`);
    } catch (err) {
      logger.error('Failed to create vault', err, { vaultName });
    } finally {
      setIsLoading(false);
    }
  };

  const handleGmailConnect = () => {
    // Gmail OAuth flow would go here
    logger.info('Gmail connection initiated');
  };

  const handleInstallExtension = () => {
    // Download extension
    logger.info('Extension installation initiated');
  };

  const renderStep = () => {
    switch (currentStep) {
      case 0:
        return (
          <div className="text-center">
            <Brain className="w-20 h-20 text-primary mx-auto mb-6" />
            <h2 className="text-2xl font-bold text-foreground mb-4">Welcome to Neuravault</h2>
            <p className="text-muted-foreground max-w-md mx-auto mb-8">
              Your AI-powered second brain. Store everything you read, write, and watch.
              Neuravault will help you remember, connect ideas, and discover insights.
            </p>
            <div className="grid grid-cols-3 gap-4 max-w-2xl mx-auto mb-8">
              <div className="p-4 bg-blue-50 dark:bg-blue-900/20 rounded-xl">
                <Upload className="w-8 h-8 text-blue-500 mx-auto mb-2" />
                <p className="text-sm font-medium text-foreground">Ingest</p>
                <p className="text-xs text-muted-foreground">Documents, URLs, Notes</p>
              </div>
              <div className="p-4 bg-green-50 dark:bg-green-900/20 rounded-xl">
                <Brain className="w-8 h-8 text-green-500 mx-auto mb-2" />
                <p className="text-sm font-medium text-foreground">Understand</p>
                <p className="text-xs text-muted-foreground">AI-powered insights</p>
              </div>
              <div className="p-4 bg-purple-50 dark:bg-purple-900/20 rounded-xl">
                <Search className="w-8 h-8 text-purple-500 mx-auto mb-2" />
                <p className="text-sm font-medium text-foreground">Retrieve</p>
                <p className="text-xs text-muted-foreground">Semantic search & chat</p>
              </div>
            </div>
          </div>
        );

      case 1:
        return (
          <div className="max-w-md mx-auto">
            <h2 className="text-2xl font-bold text-foreground mb-2">Create Your First Vault</h2>
            <p className="text-muted-foreground mb-6">
              Start by creating a vault for your knowledge. You can create more later.
            </p>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-foreground mb-1">
                  Vault Name *
                </label>
                <input
                  type="text"
                  value={vaultName}
                  onChange={(e) => setVaultName(e.target.value)}
                  placeholder="e.g., Research, Learning, Projects"
                  className="w-full px-4 py-2 border border-input rounded-lg bg-background focus:ring-2 focus:ring-primary focus:border-primary"
                  autoFocus
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-foreground mb-1">
                  Description (optional)
                </label>
                <textarea
                  value={vaultDescription}
                  onChange={(e) => setVaultDescription(e.target.value)}
                  placeholder="What will you store in this vault?"
                  rows={3}
                  className="w-full px-4 py-2 border border-input rounded-lg bg-background focus:ring-2 focus:ring-primary focus:border-primary"
                />
              </div>
              <button
                onClick={handleCreateVault}
                disabled={!vaultName.trim() || isLoading}
                className="w-full flex items-center justify-center gap-2 px-4 py-3 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed font-medium"
              >
                {isLoading ? (
                  <>
                    <Loader2 className="w-5 h-5 animate-spin" />
                    Creating...
                  </>
                ) : (
                  <>
                    Create Vault
                    <ArrowRight className="w-5 h-5" />
                  </>
                )}
              </button>
            </div>
          </div>
        );

      case 2:
        return (
          <div className="text-center">
            <Mail className="w-16 h-16 text-primary mx-auto mb-4" />
            <h2 className="text-2xl font-bold text-foreground mb-2">Connect Gmail (Optional)</h2>
            <p className="text-muted-foreground mb-6 max-w-md mx-auto">
              Import important emails to your vault. We only read emails you explicitly approve.
              Your data stays private and is never shared.
            </p>
            <div className="flex gap-4 justify-center mb-6">
              <button
                onClick={handleGmailConnect}
                className="px-6 py-3 bg-card border-2 border-border text-foreground rounded-lg hover:border-primary hover:text-primary font-medium transition-colors"
              >
                Connect Gmail
              </button>
              <button
                onClick={() => setCurrentStep((s) => s + 1)}
                className="px-6 py-3 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 font-medium"
              >
                Skip for Now
              </button>
            </div>
            <p className="text-sm text-muted-foreground">
              You can connect Gmail later in Settings
            </p>
          </div>
        );

      case 3:
        return (
          <div className="text-center">
            <LinkIcon className="w-16 h-16 text-primary mx-auto mb-4" />
            <h2 className="text-2xl font-bold text-foreground mb-2">Install Browser Extension</h2>
            <p className="text-muted-foreground mb-6 max-w-md mx-auto">
              Clip web pages, articles, and research directly to your vault with one click.
            </p>
            <div className="flex gap-4 justify-center mb-6">
              <button
                onClick={handleInstallExtension}
                className="px-6 py-3 bg-card border-2 border-border text-foreground rounded-lg hover:border-primary hover:text-primary font-medium transition-colors"
              >
                Download Extension
              </button>
              <button
                onClick={() => setCurrentStep((s) => s + 1)}
                className="px-6 py-3 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 font-medium"
              >
                Skip for Now
              </button>
            </div>
            <p className="text-sm text-muted-foreground">
              Available for Chrome, Firefox, and Edge
            </p>
          </div>
        );

      default:
        return null;
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-primary/10 via-background to-purple-50 dark:to-purple-950">
      {/* Progress Bar */}
      <div className="max-w-2xl mx-auto px-6 pt-8">
        <div className="flex items-center gap-2">
          {steps.map((_, index) => (
            <div
              key={index}
              className={`flex-1 h-2 rounded-full transition-colors ${
                index <= currentStep ? 'bg-primary' : 'bg-muted'
              }`}
            />
          ))}
        </div>
        <p className="text-sm text-muted-foreground mt-2 text-center">
          Step {currentStep + 1} of {steps.length}
        </p>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex items-center justify-center px-6 py-12">
        <div className="w-full max-w-4xl">
          {renderStep()}
        </div>
      </div>

      {/* Navigation */}
      {currentStep !== 2 && currentStep !== 3 && (
        <div className="fixed bottom-0 left-0 right-0 p-6 bg-card border-t border-border">
          <div className="max-w-2xl mx-auto flex items-center justify-between">
            <button
              onClick={() => setCurrentStep((s) => s - 1)}
              disabled={currentStep === 0}
              className="flex items-center gap-2 px-4 py-2 text-muted-foreground hover:text-foreground disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <ArrowLeft className="w-4 h-4" />
              Previous
            </button>
            {currentStep === 0 && (
              <button
                onClick={() => setCurrentStep((s) => s + 1)}
                className="flex items-center gap-2 px-6 py-3 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 font-medium"
              >
                Get Started
                <ArrowRight className="w-4 h-4" />
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
