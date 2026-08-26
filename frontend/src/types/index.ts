export interface IEvent {
  id: number;
  agent_name: string;
  payload: Record<string, any>;
  created_at: string;
}

export interface IAgentResponse {
  event: IEvent;
  message?: string;
}

export interface ICurrencyRates {
  usd_to_rub: number;
  eur_to_rub: number;
  timestamp: string;
}

export interface INewsItem {
  title: string;
  summary: string;
  url: string;
  published_at: string;
}

export interface ICriticRequest {
  idea: string;
}

export interface ICriticResponse {
  event: IEvent;
  message?: string;
}

export interface ICriticAnalysis {
  idea: string;
  critique: string;
  strengths?: string[];
  weaknesses?: string[];
  suggestions?: string[];
  risk_level?: 'low' | 'medium' | 'high';
  timestamp: string;
}

export interface ICriticEvent extends IEvent {
  payload: ICriticAnalysis;
}