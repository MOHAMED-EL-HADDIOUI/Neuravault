'use client';

import React, { useState } from 'react';
import { useRouter } from 'next/navigation';
import { createVault, uploadDocument } from '@/lib/api';
import {
  CheckCircle2, Upload, Search, Sparkles, ArrowRight,
  Folder, FileText, Zap, ChevronRight
} from 'lucide-react';
import { logger } from '@/lib/logger';

interface OnboardingStep {
  id: number;
  title: string;
  description: string;
  icon: React.ElementType;
  completed: boolean;
}

export default function OnboardingFlow() {
  const router = useRouter();
  const [currentStep, setCurrentStep] = useState(0);
  const [vaultId, setVaultId] = useState<string | null>(null);
  const [vaultName, setVaultName] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);

  const steps: OnboardingStep[] = [
    {
      id: 1,
      title: 'Create Your First Vault',
      description: 'A vault is your personal knowledge space where all your documents live.',
      icon: Folder,
      completed: !!vaultId,
    },
    {
      id: 2,
      title: 'Upload a Document',
      description: 'Add your first document to start building your knowledge base.',
      icon: Upload,
      completed: !!uploadedFile,
    },
    {
      id: 3,
      title: 'Try Semantic Search',
      description: 'Search your documents using natural language queries.',
      icon: Search,
      completed: false,
    },
  ];

  const handleCreateVault = async () => {
    if (!vaultName.trim()) return;

    setIsLoading(true);
    try {
      const vault = await createVault(vaultName, 'My first knowledge vault');
      setVaultId(vault.id);
      setCurrentStep(1);
    } catch (error) {
      logger.error('Failed to create vault', error, { vaultName });
      alert('Failed to create vault. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!e.target.files || !vaultId) return;
    const file = e.target.files[0];
    if (!file) return;

    setIsLoading(true);
    try {
      await uploadDocument(file, vaultId);
      setUploadedFile(file);
      setCurrentStep(2);
    } catch (error) {
      logger.error('Failed to upload document', error, { vaultId, filename: file.name });
      alert('Failed to upload document. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleComplete = () => {
    if (vaultId) {
      router.push(`/vault/${vaultId}/search`);
    }
  };

  const handleSkip = () => {
    router.push('/dashboard');
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-primary-50 via-background to-purple-50 dark:from-gray-900 dark:via-background dark:to-gray-900 flex items-center justify-center p-4">
      <div className="max-w-4xl w-full">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-gradient-to-br from-primary-500 to-primary-600 mb-4 shadow-lg">
            <Sparkles className="w-8 h-8 text-white" />
          </div>
          <h1 className="text-3xl font-bold text-foreground mb-2">
            Welcome to Neuravault
          </h1>
          <p className="text-muted-foreground text-lg">
            Let's get you started in 3 simple steps
          </p>
        </div>

        {/* Progress Steps */}
        <div className="flex items-center justify-center mb-12">
          {steps.map((step, index) => (
            <React.Fragment key={step.id}>
              <div className="flex flex-col items-center">
                <div
                  className={`w-12 h-12 rounded-full flex items-center justify-center transition-all ${
                    step.completed
                      ? 'bg-green-500 text-white'
                      : currentStep === index
                      ? 'bg-primary text-primary-foreground ring-4 ring-primary/20'
                      : 'bg-muted text-muted-foreground'
                  }`}
                >
                  {step.completed ? (
                    <CheckCircle2 className="w-6 h-6" />
                  ) : (
                    <step.icon className="w-6 h-6" />
                  )}
                </div>
                <span className="text-xs mt-2 text-muted-foreground hidden sm:block">
                  Step {step.id}
                </span>
              </div>
              {index < steps.length - 1 && (
                <div
                  className={`w-16 sm:w-24 h-1 mx-2 transition-all ${
                    step.completed ? 'bg-green-500' : 'bg-muted'
                  }`}
                />
              )}
            </React.Fragment>
          ))}
        </div>

        {/* Step Content */}
        <div className="bg-card rounded-2xl border border-border shadow-xl p-8 mb-6">
          {currentStep === 0 && (
            <div className="space-y-6">
              <div className="text-center">
                <Folder className="w-16 h-16 text-primary mx-auto mb-4" />
                <h2 className="text-2xl font-bold text-foreground mb-2">
                  {steps[0].title}
                </h2>
                <p className="text-muted-foreground">
                  {steps[0].description}
                </p>
              </div>

              <div className="max-w-md mx-auto space-y-4">
                <div>
                  <label className="block text-sm font-medium text-foreground mb-2">
                    Vault Name
                  </label>
                  <input
                    type="text"
                    value={vaultName}
                    onChange={(e) => setVaultName(e.target.value)}
                    placeholder="e.g., Research Papers, Work Notes, Personal..."
                    className="w-full px-4 py-3 border-2 border-border rounded-xl bg-background focus:outline-none focus:border-primary focus:ring-4 focus:ring-primary/10 transition-all"
                    autoFocus
                  />
                </div>

                <button
                  onClick={handleCreateVault}
                  disabled={!vaultName.trim() || isLoading}
                  className="w-full px-6 py-3 bg-primary text-primary-foreground rounded-xl hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed transition-all font-medium flex items-center justify-center gap-2 shadow-lg hover:shadow-xl"
                >
                  {isLoading ? (
                    <>Creating...</>
                  ) : (
                    <>
                      Create Vault
                      <ArrowRight className="w-5 h-5" />
                    </>
                  )}
                </button>
              </div>
            </div>
          )}

          {currentStep === 1 && (
            <div className="space-y-6">
              <div className="text-center">
                <Upload className="w-16 h-16 text-primary mx-auto mb-4" />
                <h2 className="text-2xl font-bold text-foreground mb-2">
                  {steps[1].title}
                </h2>
                <p className="text-muted-foreground">
                  {steps[1].description}
                </p>
              </div>

              <div className="max-w-md mx-auto">
                <label className="block w-full cursor-pointer">
                  <div className="border-2 border-dashed border-border rounded-xl p-12 text-center hover:border-primary hover:bg-primary/5 transition-all">
                    <Upload className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
                    <p className="text-foreground font-medium mb-1">
                      Click to upload or drag and drop
                    </p>
                    <p className="text-sm text-muted-foreground">
                      PDF, DOCX, TXT, MD (max 50MB)
                    </p>
                  </div>
                  <input
                    type="file"
                    onChange={handleFileUpload}
                    accept=".pdf,.docx,.txt,.md"
                    className="hidden"
                    disabled={isLoading}
                  />
                </label>

                {uploadedFile && (
                  <div className="mt-4 p-4 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-xl flex items-center gap-3">
                    <CheckCircle2 className="w-5 h-5 text-green-600 dark:text-green-400" />
                    <div className="flex-1">
                      <p className="text-sm font-medium text-green-900 dark:text-green-100">
                        {uploadedFile.name}
                      </p>
                      <p className="text-xs text-green-700 dark:text-green-300">
                        Uploaded successfully
                      </p>
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {currentStep === 2 && (
            <div className="space-y-6">
              <div className="text-center">
                <Search className="w-16 h-16 text-primary mx-auto mb-4" />
                <h2 className="text-2xl font-bold text-foreground mb-2">
                  {steps[2].title}
                </h2>
                <p className="text-muted-foreground mb-6">
                  {steps[2].description}
                </p>
              </div>

              <div className="max-w-md mx-auto space-y-4">
                <div className="bg-muted/50 rounded-xl p-6 space-y-3">
                  <h3 className="font-semibold text-foreground flex items-center gap-2">
                    <Zap className="w-5 h-5 text-primary" />
                    Try these example queries:
                  </h3>
                  <ul className="space-y-2 text-sm text-muted-foreground">
                    <li className="flex items-start gap-2">
                      <ChevronRight className="w-4 h-4 mt-0.5 text-primary" />
                      "What are the main topics in my documents?"
                    </li>
                    <li className="flex items-start gap-2">
                      <ChevronRight className="w-4 h-4 mt-0.5 text-primary" />
                      "Find notes about [your topic]"
                    </li>
                    <li className="flex items-start gap-2">
                      <ChevronRight className="w-4 h-4 mt-0.5 text-primary" />
                      "Show me documents from last week"
                    </li>
                  </ul>
                </div>

                <button
                  onClick={handleComplete}
                  className="w-full px-6 py-3 bg-primary text-primary-foreground rounded-xl hover:bg-primary/90 transition-all font-medium flex items-center justify-center gap-2 shadow-lg hover:shadow-xl"
                >
                  Start Searching
                  <ArrowRight className="w-5 h-5" />
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Skip Button */}
        <div className="text-center">
          <button
            onClick={handleSkip}
            className="text-muted-foreground hover:text-foreground transition-colors text-sm"
          >
            Skip onboarding
          </button>
        </div>
      </div>
    </div>
  );
}
