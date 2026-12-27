import {describe,it,expect} from 'vitest';
import {render,screen} from '@testing-library/react';
import {MemoryRouter} from 'react-router-dom';
import {QueryClient,QueryClientProvider} from '@tanstack/react-query';
import App from './App';

describe('CareerPilot entry screen',()=>{
  it('shows the sign-in screen and a demo exploration action',()=>{
    localStorage.clear();
    render(<QueryClientProvider client={new QueryClient()}><MemoryRouter><App/></MemoryRouter></QueryClientProvider>);
    expect(screen.getByText('Good to see you.')).toBeTruthy();
    expect(screen.getByText('Continue with Google')).toBeTruthy();
    expect(screen.getByText('Continue with Apple')).toBeTruthy();
    expect(screen.getByText('Try demo')).toBeTruthy();
  });
});
