import { createBrowserRouter, RouterProvider } from "react-router-dom";

import { Layout } from "./components/Layout";
import { CollectionPage } from "./pages/CollectionPage";
import { ExamListPage } from "./pages/ExamListPage";
import { ExamPage } from "./pages/ExamPage";
import { ExamResultPage } from "./pages/ExamResultPage";
import { ExamReviewPage } from "./pages/ExamReviewPage";
import { HomePage } from "./pages/HomePage";
import { PracticePage } from "./pages/PracticePage";
import { QuestionBankPage } from "./pages/QuestionBankPage";
import { StatisticsPage } from "./pages/StatisticsPage";

const router = createBrowserRouter([{
  path: "/", element: <Layout />, children: [
    { index: true, element: <HomePage /> },
    { path: "question-bank", element: <QuestionBankPage /> },
    { path: "practice", element: <PracticePage /> },
    { path: "exams", element: <ExamListPage /> },
    { path: "exam-attempts/:attemptId", element: <ExamPage /> },
    { path: "exam-attempts/:attemptId/result", element: <ExamResultPage /> },
    { path: "exam-attempts/:attemptId/review", element: <ExamReviewPage /> },
    { path: "wrong-questions", element: <CollectionPage mode="wrong" /> },
    { path: "bookmarks", element: <CollectionPage mode="bookmarked" /> },
    { path: "statistics", element: <StatisticsPage /> }
  ]
}]);

export function App() { return <RouterProvider router={router} />; }

