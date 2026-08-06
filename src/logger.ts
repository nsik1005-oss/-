const C = {
  reset: '\x1b[0m',
  dim: '\x1b[2m',
  bold: '\x1b[1m',
  red: '\x1b[31m',
  green: '\x1b[32m',
  yellow: '\x1b[33m',
  blue: '\x1b[34m',
  cyan: '\x1b[36m',
};

const useColor = process.stdout.isTTY && !process.env.NO_COLOR;
const paint = (code: string, s: string) => (useColor ? `${code}${s}${C.reset}` : s);

let currentStep = 0;
let totalSteps = 0;

export const logger = {
  /** Declares how many top-level steps the run has, so step() can render "[2/7]". */
  plan(total: number) {
    totalSteps = total;
    currentStep = 0;
  },
  step(message: string) {
    currentStep += 1;
    const counter = totalSteps > 0 ? `[${currentStep}/${totalSteps}] ` : '';
    console.log(`\n${paint(C.bold + C.cyan, `${counter}${message}`)}`);
  },
  info(message: string) {
    console.log(`  ${message}`);
  },
  detail(message: string) {
    console.log(paint(C.dim, `  ${message}`));
  },
  success(message: string) {
    console.log(`  ${paint(C.green, '✓')} ${message}`);
  },
  warn(message: string) {
    console.warn(`  ${paint(C.yellow, '!')} ${message}`);
  },
  error(message: string) {
    console.error(`  ${paint(C.red, '✗')} ${message}`);
  },
  link(label: string, url: string) {
    console.log(`  ${label} ${paint(C.blue, url)}`);
  },
};
