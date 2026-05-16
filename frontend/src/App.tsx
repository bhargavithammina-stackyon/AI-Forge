import { useMemo } from "react";
import { ChatPage } from "./pages/ChatPage";
import { OAuthCallback } from "./components/auth/OAuthCallback";
import TicTacToePage from "./pages/TicTacToePage";

export default function App() {
  const page = useMemo(() => {
    const pathname = window.location.pathname;
    
    if (pathname === "/auth/callback") {
      return <OAuthCallback />;
    }
    
    if (pathname === "/tictactoe") {
      return <TicTacToePage />;
    }
    
    return <ChatPage />;
  }, []);

  return page;
}
