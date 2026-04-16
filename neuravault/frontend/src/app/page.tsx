'use client';

import React, { useState, useEffect, useRef } from 'react';
import Link from 'next/link';
import { Brain, Search, MessageSquare, Network, Shield, Sparkles, Zap, Lock, ArrowRight, ChevronRight, Star, Clock, Moon, Sun } from 'lucide-react';
import { ThemeToggle } from '@/components/ThemeToggle';

export default function LandingPage() {
  const [isScrolled, setIsScrolled] = useState(false);
  const [activeFeature, setActiveFeature] = useState(0);
  const [isDark, setIsDark] = useState(false);
  const [isVisible, setIsVisible] = useState<Record<string, boolean>>({});
  const heroRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Check if dark mode is enabled
    const checkDark = () => {
      const isDarkMode = document.documentElement.classList.contains('dark');
      setIsDark(isDarkMode);
    };

    checkDark();

    // Listen for theme changes
    const observer = new MutationObserver((mutations) => {
      mutations.forEach((mutation) => {
        if (mutation.attributeName === 'class') {
          checkDark();
        }
      });
    });

    observer.observe(document.documentElement, { attributes: true });

    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    const handleScroll = () => setIsScrolled(window.scrollY > 20);
    window.addEventListener('scroll', handleScroll);

    const interval = setInterval(() => {
      setActiveFeature((prev) => (prev + 1) % 4);
    }, 5000);

    return () => {
      window.removeEventListener('scroll', handleScroll);
      clearInterval(interval);
    };
  }, []);

  // Intersection Observer for scroll animations
  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            setIsVisible((prev) => ({ ...prev, [entry.target.id]: true }));
          }
        });
      },
      { threshold: 0.1, rootMargin: '0px 0px -50px 0px' }
    );

    // Observe all sections
    document.querySelectorAll('section[id]').forEach((section) => {
      observer.observe(section);
    });

    return () => observer.disconnect();
  }, []);

  const features = [
    {
      icon: <Search className="w-6 h-6" />,
      title: 'Semantic Search',
      description: 'Search by meaning, not keywords. Find relevant documents even when you don\'t remember the exact words.',
      color: 'from-blue-500 to-cyan-500',
      darkColor: 'from-blue-400 to-cyan-400',
    },
    {
      icon: <MessageSquare className="w-6 h-6" />,
      title: 'RAG Chat',
      description: 'Ask questions across your entire knowledge base. Get answers grounded in your documents with citations.',
      color: 'from-violet-500 to-purple-500',
      darkColor: 'from-violet-400 to-purple-400',
    },
    {
      icon: <Network className="w-6 h-6" />,
      title: 'Knowledge Graph',
      description: 'Visualize connections between ideas. Discover unexpected relationships across your documents.',
      color: 'from-emerald-500 to-teal-500',
      darkColor: 'from-emerald-400 to-teal-400',
    },
    {
      icon: <Sparkles className="w-6 h-6" />,
      title: 'Auto-Tagging',
      description: 'AI-powered topic detection. Your documents are automatically organized by theme and content.',
      color: 'from-amber-500 to-orange-500',
      darkColor: 'from-amber-400 to-orange-400',
    },
  ];

  const testimonials = [
    {
      quote: "Neuravault has completely transformed how I organize my research. The semantic search is like having a second brain.",
      author: "Dr. Sarah Chen",
      role: "Research Scientist",
    },
    {
      quote: "I can't imagine going back to regular note-taking apps. The knowledge graph helps me see connections I never noticed before.",
      author: "Marcus Johnson",
      role: "Product Manager",
    },
    {
      quote: "The RAG chat feature is incredibly powerful. It's like having an AI assistant that knows everything I've ever read.",
      author: "Emily Rodriguez",
      role: "Graduate Student",
    },
  ];

  const getAnimationClass = (sectionId: string, animation: string) => {
    return isVisible[sectionId] ? animation : 'opacity-0';
  };

  return (
    <div className="min-h-screen bg-background text-foreground transition-colors duration-300">
      {/* Floating Header */}
      <header
        className={`fixed top-0 left-0 right-0 z-50 transition-[background-color,border-color,box-shadow,transform,opacity,color] duration-300 ${
          isScrolled
            ? 'bg-background/80 backdrop-blur-md shadow-soft border-b border-border/50'
            : 'bg-transparent'
        }`}
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-4">
          <div className="flex items-center justify-between">
            <Link href="/" className="flex items-center gap-2 group">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-primary-500 to-primary-600 flex items-center justify-center shadow-lg shadow-primary-500/25 group-hover:shadow-primary-500/40 transition-[background-color,border-color,box-shadow,transform,opacity,color] animate-pulse-soft">
                <Brain className="w-6 h-6 text-white" />
              </div>
              <span className="text-xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-foreground to-foreground/70">
                Neuravault
              </span>
            </Link>
            <nav className="hidden md:flex items-center gap-6">
              <a href="#features" className="text-sm font-medium text-muted-foreground hover:text-foreground transition-colors">
                Features
              </a>
              <a href="#how-it-works" className="text-sm font-medium text-muted-foreground hover:text-foreground transition-colors">
                How it works
              </a>
              <a href="#testimonials" className="text-sm font-medium text-muted-foreground hover:text-foreground transition-colors">
                Testimonials
              </a>
              <Link
                href="/login"
                className="text-sm font-medium text-muted-foreground hover:text-foreground transition-colors"
              >
                Sign in
              </Link>
              <ThemeToggle variant="icon" />
              <Link
                href="/signup"
                className="px-5 py-2.5 bg-primary text-primary-foreground text-sm font-medium rounded-full hover:bg-primary/90 transition-[background-color,border-color,box-shadow,transform,opacity,color] hover:shadow-lg hover:shadow-primary/25 hover:-translate-y-0.5"
              >
                Get Started
              </Link>
            </nav>
            {/* Mobile menu button */}
            <button
              className="md:hidden p-2.5 rounded-lg hover:bg-muted transition-colors focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
              aria-label="Open navigation menu"
            >
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
              </svg>
            </button>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section id="hero" ref={heroRef} className="relative pt-32 pb-20 lg:pt-40 lg:pb-32 overflow-hidden">
        {/* Background gradient */}
        <div className="absolute inset-0 bg-gradient-to-b from-primary-50/50 via-background to-background dark:from-primary-950/30 dark:via-background" />
        <div className="absolute top-0 right-0 w-1/2 h-1/2 bg-gradient-to-bl from-primary-100/40 to-transparent blur-3xl dark:from-primary-900/30 animate-pulse-soft" />
        <div className="absolute bottom-0 left-0 w-1/3 h-1/3 bg-gradient-to-tr from-secondary-100/40 to-transparent blur-3xl dark:from-secondary-900/30 animate-pulse-soft" style={{ animationDelay: '1s' }} />

        <div className="relative max-w-7xl mx-auto px-4 sm:px-6">
          <div className="max-w-4xl mx-auto text-center">
            {/* Badge */}
            <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-primary-100/80 dark:bg-primary-900/30 text-primary-700 dark:text-primary-300 text-sm font-medium mb-8 animate-fade-in border border-primary-200/50 dark:border-primary-800/50" style={{ animationDelay: '0.1s' }}>
              <Sparkles className="w-4 h-4 animate-pulse" />
              <span>Powered by Gemini Embedding 2</span>
            </div>

            <h1 className="text-5xl sm:text-6xl lg:text-7xl font-bold text-foreground mb-6 leading-tight animate-slide-up" style={{ animationDelay: '0.2s' }}>
              Your AI-Powered
              <span className="block bg-clip-text text-transparent bg-gradient-to-r from-primary-500 via-primary-600 to-secondary-500 animate-gradient">
                Knowledge OS
              </span>
            </h1>

            <p className="text-xl text-muted-foreground mb-10 max-w-2xl mx-auto animate-slide-up" style={{ animationDelay: '0.3s' }}>
              Store everything. Forget nothing. Understand everything.
              Harness the power of semantic search and AI to unlock your second brain.
            </p>

            <div className="flex flex-col sm:flex-row items-center justify-center gap-4 animate-slide-up" style={{ animationDelay: '0.4s' }}>
              <Link
                href="/signup"
                className="group px-8 py-4 bg-primary text-primary-foreground rounded-full text-lg font-medium hover:bg-primary/90 transition-[background-color,border-color,box-shadow,transform,opacity,color] shadow-lg shadow-primary/25 hover:shadow-xl hover:shadow-primary/30 hover:-translate-y-1 flex items-center gap-2 animate-pulse-soft"
              >
                Start Your Free Vault
                <ArrowRight className="w-5 h-5 transition-transform group-hover:translate-x-1" />
              </Link>
              <Link
                href="/login"
                className="px-8 py-4 bg-card text-foreground rounded-full text-lg font-medium border border-border hover:border-border/80 hover:bg-accent transition-[background-color,border-color,box-shadow,transform,opacity,color] hover:-translate-y-0.5"
              >
                Sign In
              </Link>
            </div>

            {/* Stats */}
            <div className="mt-16 grid grid-cols-3 gap-8 max-w-lg mx-auto animate-fade-in" style={{ animationDelay: '0.6s' }}>
              <div className="text-center group cursor-default">
                <div className="text-3xl font-bold text-foreground group-hover:scale-110 transition-transform duration-300">10K+</div>
                <div className="text-sm text-muted-foreground">Active Users</div>
              </div>
              <div className="text-center border-x border-border group cursor-default">
                <div className="text-3xl font-bold text-foreground group-hover:scale-110 transition-transform duration-300">1M+</div>
                <div className="text-sm text-muted-foreground">Documents</div>
              </div>
              <div className="text-center group cursor-default">
                <div className="text-3xl font-bold text-foreground group-hover:scale-110 transition-transform duration-300">99.9%</div>
                <div className="text-sm text-muted-foreground">Uptime</div>
              </div>
            </div>
          </div>

          {/* Hero Image / Demo */}
          <div className="mt-20 relative animate-fade-in" style={{ animationDelay: '0.8s' }}>
            <div className="absolute inset-0 bg-gradient-to-t from-background via-transparent to-transparent z-10 pointer-events-none" />
            <div className="relative rounded-2xl overflow-hidden shadow-2xl shadow-foreground/5 border border-border bg-card hover:shadow-glow transition-shadow duration-500">
              <div className="bg-muted/50 border-b border-border px-4 py-3 flex items-center gap-2">
                <div className="flex gap-1.5">
                  <div className="w-3 h-3 rounded-full bg-red-400 animate-pulse" style={{ animationDelay: '0ms' }} />
                  <div className="w-3 h-3 rounded-full bg-amber-400 animate-pulse" style={{ animationDelay: '150ms' }} />
                  <div className="w-3 h-3 rounded-full bg-green-400 animate-pulse" style={{ animationDelay: '300ms' }} />
                </div>
                <div className="flex-1 text-center text-sm text-muted-foreground animate-pulse-soft">Neuravault Dashboard</div>
              </div>
              <div className="p-6 grid grid-cols-3 gap-4 bg-background">
                {/* Mock Search */}
                <div className="col-span-2 space-y-4">
                  <div className="flex items-center gap-2 px-4 py-3 bg-muted/50 rounded-lg border border-border animate-slide-up" style={{ animationDelay: '0.1s' }}>
                    <Search className="w-5 h-5 text-muted-foreground" />
                    <span className="text-muted-foreground">Search your knowledge...</span>
                  </div>
                  <div className="space-y-2">
                    {[1, 2, 3].map((i) => (
                      <div key={i} className="p-4 bg-card rounded-lg border border-border shadow-sm animate-slide-up" style={{ animationDelay: `${0.2 + i * 0.1}s` }}>
                        <div className="flex items-center gap-2 mb-2">
                          <div className="w-2 h-2 rounded-full bg-primary animate-pulse" />
                          <div className="h-4 w-32 bg-muted rounded animate-shimmer" />
                        </div>
                        <div className="h-3 w-full bg-muted/50 rounded mb-1 animate-shimmer" style={{ animationDelay: '0.2s' }} />
                        <div className="h-3 w-2/3 bg-muted/50 rounded animate-shimmer" style={{ animationDelay: '0.4s' }} />
                      </div>
                    ))}
                  </div>
                </div>
                {/* Mock Sidebar */}
                <div className="space-y-3">
                  <div className="p-4 bg-gradient-to-br from-primary-50 to-primary-100 dark:from-primary-900/20 dark:to-primary-800/20 rounded-lg border border-primary-200 dark:border-primary-800 animate-scale-in" style={{ animationDelay: '0.3s' }}>
                    <div className="flex items-center gap-2 mb-2">
                      <Brain className="w-5 h-5 text-primary-600 dark:text-primary-400 animate-pulse-soft" />
                      <span className="font-medium text-primary-900 dark:text-primary-300">AI Assistant</span>
                    </div>
                    <div className="h-2 w-full bg-primary-200 dark:bg-primary-800 rounded-full mb-2 animate-pulse" />
                    <div className="h-2 w-2/3 bg-primary-200 dark:bg-primary-800 rounded-full animate-pulse" style={{ animationDelay: '0.3s' }} />
                  </div>
                  {[1, 2].map((i) => (
                    <div key={i} className="p-3 bg-card rounded-lg border border-border animate-slide-left" style={{ animationDelay: `${0.4 + i * 0.1}s` }}>
                      <div className="h-3 w-20 bg-muted rounded mb-2 animate-shimmer" />
                      <div className="h-2 w-full bg-muted/50 rounded animate-shimmer" style={{ animationDelay: '0.2s' }} />
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className={`py-24 bg-muted/30 transition-[background-color,border-color,box-shadow,transform,opacity,color] duration-700 ${getAnimationClass('features', 'animate-fade-in')}`}>
        <div className="max-w-7xl mx-auto px-4 sm:px-6">
          <div className="text-center mb-16">
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-primary/10 text-primary text-sm font-medium mb-4 animate-bounce-soft">
              <Zap className="w-4 h-4" />
              Powerful Features
            </span>
            <h2 className="text-4xl font-bold text-foreground mb-4 animate-slide-up" style={{ animationDelay: '0.1s' }}>
              Everything you need to manage knowledge
            </h2>
            <p className="text-xl text-muted-foreground max-w-2xl mx-auto animate-slide-up" style={{ animationDelay: '0.2s' }}>
              Built for researchers, writers, students, and anyone who wants to build their second brain.
            </p>
          </div>

          {/* Feature Tabs */}
          <div className="grid lg:grid-cols-2 gap-12 items-center">
            {/* Feature List */}
            <div className="space-y-4">
              {features.map((feature, index) => (
                <button
                  key={index}
                  onClick={() => setActiveFeature(index)}
                  className={`w-full text-left p-5 rounded-xl transition-[background-color,border-color,box-shadow,transform,opacity,color] duration-500 ${
                    activeFeature === index
                      ? 'bg-card border-2 border-primary/20 shadow-lg shadow-primary/5 scale-[1.02]'
                      : 'bg-card border-2 border-transparent hover:border-border hover:bg-accent/50 hover:scale-[1.01]'
                  } animate-slide-up`}
                  style={{ animationDelay: `${0.1 + index * 0.1}s` }}
                >
                  <div className="flex items-start gap-4">
                    <div className={`w-12 h-12 rounded-xl bg-gradient-to-br ${isDark ? feature.darkColor : feature.color} flex items-center justify-center text-white shadow-lg transition-transform duration-300 ${activeFeature === index ? 'scale-110' : ''}`}>
                      {feature.icon}
                    </div>
                    <div className="flex-1">
                      <h3 className={`font-semibold text-lg mb-1 transition-colors duration-300 ${
                        activeFeature === index ? 'text-foreground' : 'text-foreground/80'
                      }`}>
                        {feature.title}
                      </h3>
                      <p className={`text-sm leading-relaxed transition-colors duration-300 ${
                        activeFeature === index ? 'text-muted-foreground' : 'text-muted-foreground/70'
                      }`}>
                        {feature.description}
                      </p>
                    </div>
                  </div>
                </button>
              ))}
            </div>

            {/* Feature Visual */}
            <div className="relative animate-scale-in" style={{ animationDelay: '0.3s' }}>
              <div className={`absolute inset-0 bg-gradient-to-r from-primary-200 to-secondary-200 dark:from-primary-900/30 dark:to-secondary-900/30 rounded-3xl blur-3xl opacity-30 transition-opacity duration-500 ${activeFeature !== undefined ? 'opacity-50' : ''}`} />
              <div className="relative bg-card rounded-2xl shadow-2xl shadow-foreground/5 border border-border overflow-hidden hover:shadow-glow transition-shadow duration-500">
                <div className="bg-muted/50 border-b border-border px-4 py-3 flex items-center gap-2">
                  <div className="flex gap-1.5">
                    <div className="w-3 h-3 rounded-full bg-red-400 animate-pulse" style={{ animationDelay: '0ms' }} />
                    <div className="w-3 h-3 rounded-full bg-amber-400 animate-pulse" style={{ animationDelay: '150ms' }} />
                    <div className="w-3 h-3 rounded-full bg-green-400 animate-pulse" style={{ animationDelay: '300ms' }} />
                  </div>
                  <div className="flex-1 text-center text-sm text-muted-foreground animate-pulse-soft">{features[activeFeature].title}</div>
                </div>
                <div className="p-8 h-80 flex items-center justify-center bg-gradient-to-br from-muted/30 to-background">
                  <div className={`w-24 h-24 rounded-3xl bg-gradient-to-br ${isDark ? features[activeFeature].darkColor : features[activeFeature].color} flex items-center justify-center text-white shadow-2xl animate-pulse-soft`}>
                    {React.isValidElement(features[activeFeature].icon) &&
                      React.cloneElement(features[activeFeature].icon as React.ReactElement<{ className?: string }>, { className: 'w-12 h-12' })
                    }
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* How It Works Section */}
      <section id="how-it-works" className={`py-24 transition-[background-color,border-color,box-shadow,transform,opacity,color] duration-700 ${getAnimationClass('how-it-works', 'animate-fade-in')}`}>
        <div className="max-w-7xl mx-auto px-4 sm:px-6">
          <div className="text-center mb-16">
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-secondary/10 text-secondary-foreground text-sm font-medium mb-4 animate-bounce-soft">
              <Sparkles className="w-4 h-4" />
              How It Works
            </span>
            <h2 className="text-4xl font-bold text-foreground mb-4 animate-slide-up" style={{ animationDelay: '0.1s' }}>
              Three simple steps to supercharge your knowledge
            </h2>
            <p className="text-xl text-muted-foreground max-w-2xl mx-auto animate-slide-up" style={{ animationDelay: '0.2s' }}>
              Get started in minutes and transform how you manage and retrieve information.
            </p>
          </div>

          <div className="grid md:grid-cols-3 gap-8">
            {[
              {
                step: '01',
                title: 'Upload Documents',
                description: 'Upload PDFs, web pages, notes, or audio files. Our AI automatically extracts and processes the content.',
                icon: <Zap className="w-6 h-6" />,
                color: 'from-blue-500 to-cyan-500',
              },
              {
                step: '02',
                title: 'AI Processing',
                description: 'Gemini Embedding 2 creates semantic embeddings and discovers connections between your documents.',
                icon: <Brain className="w-6 h-6" />,
                color: 'from-violet-500 to-purple-500',
              },
              {
                step: '03',
                title: 'Search & Chat',
                description: 'Find anything instantly with semantic search or chat with your knowledge using natural language.',
                icon: <MessageSquare className="w-6 h-6" />,
                color: 'from-emerald-500 to-teal-500',
              },
            ].map((item, index) => (
              <div
                key={index}
                className="relative group animate-slide-up"
                style={{ animationDelay: `${0.3 + index * 0.15}s` }}
              >
                <div className="absolute inset-0 bg-gradient-to-br from-primary-100 to-secondary-100 dark:from-primary-900/20 dark:to-secondary-900/20 rounded-2xl blur-xl opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
                <div className="relative bg-card rounded-2xl border border-border p-8 h-full hover:border-primary/20 hover:shadow-lg transition-[background-color,border-color,box-shadow,transform,opacity,color] duration-300 group-hover:scale-[1.02] group-hover:-translate-y-1">
                  <div className="text-6xl font-bold text-muted/30 absolute top-4 right-4 group-hover:scale-110 transition-transform duration-300">
                    {item.step}
                  </div>
                  <div className={`w-14 h-14 rounded-2xl bg-gradient-to-br ${item.color} flex items-center justify-center text-white shadow-lg mb-6 group-hover:scale-110 group-hover:rotate-3 transition-[background-color,border-color,box-shadow,transform,opacity,color] duration-300`}>
                    {item.icon}
                  </div>
                  <h3 className="text-xl font-semibold text-foreground mb-3 group-hover:text-primary transition-colors duration-300">{item.title}</h3>
                  <p className="text-muted-foreground leading-relaxed">{item.description}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Testimonials Section */}
      <section id="testimonials" className={`py-24 bg-muted/30 transition-[background-color,border-color,box-shadow,transform,opacity,color] duration-700 ${getAnimationClass('testimonials', 'animate-fade-in')}`}>
        <div className="max-w-7xl mx-auto px-4 sm:px-6">
          <div className="text-center mb-16">
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-primary/10 text-primary text-sm font-medium mb-4 animate-bounce-soft">
              <Star className="w-4 h-4" />
              Testimonials
            </span>
            <h2 className="text-4xl font-bold text-foreground mb-4 animate-slide-up" style={{ animationDelay: '0.1s' }}>
              Loved by knowledge workers
            </h2>
            <p className="text-xl text-muted-foreground max-w-2xl mx-auto animate-slide-up" style={{ animationDelay: '0.2s' }}>
              See what our users are saying about their experience with Neuravault.
            </p>
          </div>

          <div className="grid md:grid-cols-3 gap-6">
            {testimonials.map((testimonial, index) => (
              <div
                key={index}
                className="bg-card rounded-2xl border border-border p-6 hover:border-primary/20 hover:shadow-lg transition-[background-color,border-color,box-shadow,transform,opacity,color] duration-300 animate-slide-up group"
                style={{ animationDelay: `${0.3 + index * 0.1}s` }}
              >
                <div className="flex gap-1 mb-4">
                  {[...Array(5)].map((_, i) => (
                    <Star key={i} className="w-4 h-4 fill-primary text-primary group-hover:scale-110 transition-transform" style={{ transitionDelay: `${i * 50}ms` }} />
                  ))}
                </div>
                <p className="text-foreground leading-relaxed mb-6">&ldquo;{testimonial.quote}&rdquo;</p>
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-full bg-gradient-to-br from-primary-400 to-primary-600 flex items-center justify-center text-white font-semibold text-sm group-hover:scale-110 transition-transform duration-300">
                    {testimonial.author.split(' ').map(n => n[0]).join('')}
                  </div>
                  <div>
                    <div className="font-medium text-foreground">{testimonial.author}</div>
                    <div className="text-sm text-muted-foreground">{testimonial.role}</div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Trust Section */}
      <section id="trust" className={`py-20 transition-[background-color,border-color,box-shadow,transform,opacity,color] duration-700 ${getAnimationClass('trust', 'animate-fade-in')}`}>
        <div className="max-w-7xl mx-auto px-4 sm:px-6 text-center">
          <h2 className="text-3xl font-bold text-foreground mb-4 animate-slide-up" style={{ animationDelay: '0.1s' }}>
            Your knowledge, your control
          </h2>
          <p className="text-lg text-muted-foreground mb-12 max-w-2xl mx-auto animate-slide-up" style={{ animationDelay: '0.2s' }}>
            Built with privacy and security at its core. Self-host or use our cloud - your data always belongs to you.
          </p>
          <div className="grid md:grid-cols-3 gap-8">
            {[
              { icon: <Lock className="w-8 h-8" />, title: "Private by Default", description: "Your documents are never used to train AI models." },
              { icon: <Shield className="w-8 h-8" />, title: "Self-Hostable", description: "Deploy on your own infrastructure for complete control." },
              { icon: <Zap className="w-8 h-8" />, title: "Lightning Fast", description: "HNSW indexing delivers millisecond search results." },
            ].map((item, index) => (
              <div
                key={index}
                className="p-6 bg-card rounded-2xl border border-border shadow-sm hover:shadow-md transition-[background-color,border-color,box-shadow,transform,opacity,color] duration-300 hover:border-primary/20 hover:-translate-y-1 group animate-slide-up"
                style={{ animationDelay: `${0.3 + index * 0.1}s` }}
              >
                <div className="w-12 h-12 rounded-xl bg-primary/10 flex items-center justify-center text-primary mb-4 group-hover:scale-110 group-hover:bg-primary/20 transition-[background-color,border-color,box-shadow,transform,opacity,color] duration-300">
                  {item.icon}
                </div>
                <h3 className="font-semibold text-foreground mb-2">{item.title}</h3>
                <p className="text-muted-foreground text-sm leading-relaxed">{item.description}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-24 bg-gradient-to-br from-primary-600 to-primary-700 relative overflow-hidden">
        {/* Decorative elements */}
        <div className="absolute inset-0 overflow-hidden">
          <div className="absolute top-0 left-1/4 w-96 h-96 bg-white/10 rounded-full blur-3xl animate-pulse-soft" />
          <div className="absolute bottom-0 right-1/4 w-96 h-96 bg-white/10 rounded-full blur-3xl animate-pulse-soft" style={{ animationDelay: '1s' }} />
        </div>

        <div className="relative max-w-4xl mx-auto px-4 text-center">
          <h2 className="text-4xl font-bold text-white mb-4 animate-slide-up" style={{ animationDelay: '0.1s' }}>
            Ready to unlock your second brain?
          </h2>
          <p className="text-xl text-primary-100 mb-8 animate-slide-up" style={{ animationDelay: '0.2s' }}>
            Join thousands of researchers, writers, and learners using Neuravault.
          </p>
          <div className="flex flex-col sm:flex-row items-center justify-center gap-4 animate-slide-up" style={{ animationDelay: '0.3s' }}>
            <Link
              href="/signup"
              className="group px-8 py-4 bg-white text-primary-600 rounded-full text-lg font-semibold hover:bg-primary-50 transition-[background-color,border-color,box-shadow,transform,opacity,color] shadow-xl hover:shadow-2xl hover:-translate-y-1 flex items-center gap-2 animate-bounce-soft"
            >
              Start Free Trial
              <ArrowRight className="w-5 h-5 transition-transform group-hover:translate-x-1" />
            </Link>
            <Link
              href="/login"
              className="px-8 py-4 bg-primary-400/30 text-white rounded-full text-lg font-medium hover:bg-primary-400/40 transition-[background-color,border-color,box-shadow,transform,opacity,color] border border-primary-400/50 hover:-translate-y-0.5"
            >
              Sign In
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-12 bg-card border-t border-border">
        <div className="max-w-7xl mx-auto px-4 sm:px-6">
          <div className="flex flex-col md:flex-row items-center justify-between gap-4 animate-fade-in">
            <div className="flex items-center gap-2 group cursor-pointer">
              <Brain className="w-6 h-6 text-primary group-hover:animate-pulse-soft" />
              <span className="font-bold text-lg text-foreground">Neuravault</span>
            </div>
            <p className="text-muted-foreground text-sm">
              Built with Gemini Embedding 2 â€” powering the future of personal knowledge.
            </p>
            <div className="flex items-center gap-6 text-sm text-muted-foreground">
              <a href="#" className="hover:text-foreground transition-colors hover:underline">Privacy</a>
              <a href="#" className="hover:text-foreground transition-colors hover:underline">Terms</a>
              <a href="#" className="hover:text-foreground transition-colors flex items-center gap-1 hover:underline">
                <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 24 24">
                  <path d="M12 0c-6.626 0-12 5.373-12 12 0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23.957-.266 1.983-.399 3.003-.404 1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576 4.765-1.589 8.199-6.086 8.199-11.386 0-6.627-5.373-12-12-12z"/>
                </svg>
                GitHub
              </a>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}

function TrustCard({ icon, title, description }: { icon: React.ReactNode; title: string; description: string }) {
  return (
    <div className="p-6 bg-card rounded-2xl border border-border shadow-sm hover:shadow-md transition-[background-color,border-color,box-shadow,transform,opacity,color] duration-300 hover:border-primary/20 hover:-translate-y-1 group">
      <div className="w-12 h-12 rounded-xl bg-primary/10 flex items-center justify-center text-primary mb-4 group-hover:scale-110 group-hover:bg-primary/20 transition-[background-color,border-color,box-shadow,transform,opacity,color] duration-300">
        {icon}
      </div>
      <h3 className="font-semibold text-foreground mb-2">{title}</h3>
      <p className="text-muted-foreground text-sm leading-relaxed">{description}</p>
    </div>
  );
}

