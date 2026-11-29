import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart,
  Legend,
  LinearScale,
  Tooltip,
} from 'chart.js'

Chart.register(ArcElement, BarElement, CategoryScale, LinearScale, Tooltip, Legend)
Chart.defaults.font.family = '"Inter", ui-sans-serif, system-ui, sans-serif'
Chart.defaults.font.size = 12
