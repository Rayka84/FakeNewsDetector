import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score, precision_score, recall_score
from . import config

def evaluate_model(model, X_te, y_te, name):
    pred = model.predict(X_te)
    r = {'accuracy': accuracy_score(y_te, pred), 'precision_fake': precision_score(y_te, pred, pos_label='fake', zero_division=0), 'recall_fake': recall_score(y_te, pred, pos_label='fake', zero_division=0), 'f1_fake': f1_score(y_te, pred, pos_label='fake', zero_division=0), 'report': classification_report(y_te, pred, zero_division=0)}
    cm = confusion_matrix(y_te, pred, labels=config.LABELS)
    plt.figure(figsize=(4, 3))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', xticklabels=config.LABELS, yticklabels=config.LABELS)
    plt.xlabel('Predicted')
    plt.ylabel('Actual')
    plt.title(name)
    plt.tight_layout()
    plt.savefig(config.FIG_DIR / f'cm_{name}.png')
    plt.close()
    err = X_te[pred != y_te.values].to_frame('content').assign(actual=y_te[pred != y_te.values], predicted=pred[pred != y_te.values])
    err.to_csv(config.FIG_DIR.parent / f'errors_{name}.csv', index=False)
    print(f"\n== {name} ==\n{r['report']}\n{cm}")
    return r

def save_report(results):
    lines = ['# نتایج ارزیابی (خط مبنا)\n', '| مدل | Accuracy | Precision(fake) | Recall(fake) | F1(fake) |', '|---|---|---|---|---|']
    for k, r in results.items():
        lines.append(f"| {k} | {r['accuracy']:.3f} | {r['precision_fake']:.3f} | {r['recall_fake']:.3f} | {r['f1_fake']:.3f} |")
    config.REPORT_PATH.write_text('\n'.join(lines), encoding='utf-8')
