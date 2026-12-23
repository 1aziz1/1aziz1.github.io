// Made-up example: a company opens a second shop.
export const sample = {
  start: '2027-01-11', deadline: '2027-04-23',
  tasks: [
    { id: 'a', name: 'Sign the lease', low: 5, likely: 8, high: 20, after: [] },
    { id: 'b', name: 'Shop design', low: 8, likely: 10, high: 18, after: ['a'] },
    { id: 'c', name: 'Permits', low: 10, likely: 15, high: 40, after: ['a'] },
    { id: 'd', name: 'Building work', low: 20, likely: 25, high: 40, after: ['b', 'c'] },
    { id: 'e', name: 'Order furniture', low: 15, likely: 20, high: 35, after: ['b'] },
    { id: 'f', name: 'Hire the team', low: 15, likely: 25, high: 45, after: ['a'] },
    { id: 'g', name: 'Train the team', low: 5, likely: 5, high: 8, after: ['f'] },
    { id: 'h', name: 'Install furniture', low: 3, likely: 5, high: 8, after: ['d', 'e'] },
    { id: 'i', name: 'Till and stock system', low: 4, likely: 6, high: 14, after: ['d'] },
    { id: 'j', name: 'Fill the shelves', low: 3, likely: 4, high: 7, after: ['h', 'i'] },
    { id: 'k', name: 'Opening day', low: 1, likely: 1, high: 2, after: ['g', 'j'] },
  ],
};
