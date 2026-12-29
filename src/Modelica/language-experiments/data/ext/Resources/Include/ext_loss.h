#ifndef EXT_LOSS_H_
#define EXT_LOSS_H_

/* Heat loss G (Ti - To) of the room of the language series (language data, L3-3). Standard C only. */
static double ext_loss(double G, double Ti, double To)
{
  return G * (Ti - To);
}

#endif
